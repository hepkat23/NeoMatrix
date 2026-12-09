"""Calibre as a member of Trinity's shared highlight folder (Syncthing, ~/Trinity).

Trinity (the reader app) keeps one JSON file per book per device:
    annotations/<docId>/<deviceKey>.json  ->  {version, device, notes: [...], seen: [...]}
Positions are KOReader xpointers (pos1 exclusive); docId = md5 of the book's file name.
This module reads every device's file, brings the highlights into Calibre's viewer
annotations, and writes Calibre's own file with the same rules as the readers:
each device writes only its own file; a highlight counts as deleted here only if this
device had seen it; newest `updated` wins; deletes are tombstones.
"""
import hashlib
import json
import os
import re
import socket
import time
import unicodedata
import uuid as uuidlib
import zipfile
from datetime import datetime, timezone

try:
    from calibre_plugins.frankenboox.reader_bridge import tag, utf16
except ImportError:
    from reader_bridge import tag, utf16

DEFAULT_FOLDER = os.path.expanduser('~/Trinity')
CALIBRE_COLORS = ('yellow', 'green', 'blue', 'red', 'purple')


# ---------- identity ----------

def id_for(pos0, pos1):
    return hashlib.md5((pos0 + '|' + pos1).encode('utf-8')).hexdigest()[:16]


def doc_ids_for_name(name):
    """Trinity's file-name ids (KOReader 'filename' matching), NFC and NFD spellings."""
    out = []
    for form in (None, 'NFC', 'NFD'):
        n = unicodedata.normalize(form, name) if form else name
        h = hashlib.md5(n.encode('utf-8')).hexdigest()
        if h not in out:
            out.append(h)
    return out


def device_key(prefs_id):
    host = re.sub(r'[^A-Za-z0-9]+', '-', socket.gethostname().split('.')[0]).strip('-') or 'Mac'
    return 'Calibre-' + host + '-' + prefs_id[:6].lower()


# ---------- positions: KOReader xpointer <-> Calibre chapter text offset ----------

def raw_spine(epub_path):
    """Zip paths of the OPF spine, in order (KOReader DocFragment[n] = item n-1)."""
    with zipfile.ZipFile(epub_path) as z:
        container = z.read('META-INF/container.xml').decode('utf-8', 'replace')
        opf_path = re.search(r'full-path="([^"]+)"', container).group(1)
        opf = z.read(opf_path).decode('utf-8', 'replace')
    base = opf_path.rsplit('/', 1)[0] + '/' if '/' in opf_path else ''
    manifest = {}
    for m in re.finditer(r'<(?:\w+:)?item\b[^>]*>', opf):
        tag_text = m.group(0)
        i = re.search(r'\bid="([^"]+)"', tag_text)
        h = re.search(r'\bhref="([^"]+)"', tag_text)
        if i and h:
            manifest[i.group(1)] = h.group(1)
    out = []
    for m in re.finditer(r'<(?:\w+:)?itemref\b[^>]*\bidref="([^"]+)"', opf):
        href = manifest.get(m.group(1))
        if href:
            from urllib.parse import unquote
            path = os.path.normpath(base + unquote(href.split('#')[0])).replace(os.sep, '/')
            out.append(path)
    return out


def _slots(chapter):
    """Every text slot in the chapter, in the same order Chapter builds its text:
    (owner element, slot k (0 = el.text, j = tail of j-th child), flat start, text)."""
    slots = []
    pos = [0]

    def visit(el):
        if tag(el) in ('script', 'style', 'head'):
            return
        if el.text:
            slots.append((el, 0, pos[0], el.text)); pos[0] += len(el.text)
        for j, child in enumerate(el, 1):
            if isinstance(child.tag, str):
                visit(child)
            if child.tail:
                slots.append((el, j, pos[0], child.tail)); pos[0] += len(child.tail)
    visit(chapter.root)
    return slots


def _body(chapter):
    return next((el for el in chapter.root if tag(el) == 'body'), None)


def _texts(el):
    """The element's own non-blank text nodes as (slot k, text) in document order."""
    out = []
    if el.text and el.text.strip():
        out.append((0, el.text))
    for j, child in enumerate(el, 1):
        if child.tail and child.tail.strip():
            out.append((j, child.tail))
    return out


def xp_to_offset(chapter, xp, slots=None):
    """Flat text offset in the Calibre chapter for an xpointer's in-chapter part, or None."""
    off = re.search(r'\.(\d+)$', xp or '')
    path = xp[:off.start()] if off else (xp or '')
    m = re.match(r'^/body/DocFragment\[\d+]/body((?:/[^/]+)*)$', path)
    if not m:
        return None
    body = _body(chapter)
    if body is None:
        return None
    node, slot, offset = body, None, int(off.group(1)) if off else 0
    for seg in [s for s in m.group(1).split('/') if s]:
        sm = re.match(r'^([^\[]+)(?:\[(\d+)])?$', seg)
        if not sm:
            return None
        name, k = sm.group(1), int(sm.group(2) or 1)
        if name == 'text()':
            texts = _texts(node)
            if not 0 < k <= len(texts):
                return None
            slot = texts[k - 1][0]
            break
        same = [c for c in node if isinstance(c.tag, str) and tag(c) == name]
        if not 0 < k <= len(same):
            return None
        node = same[k - 1]
    slots = slots if slots is not None else _slots(chapter)
    if slot is None:  # an element: its first real text, offset 0
        first = next(((el, k) for el, k, s, t in slots if t.strip() and _inside(el, node, k)), None)
        if first is None:
            return None
        node, slot, offset = first[0], first[1], 0
    for el, k, start, text in slots:
        if el is node and k == slot:
            return start + min(offset, len(text))
    return None


def _inside(el, node, k):
    """True if slot (el, k) lies inside `node` (el is node itself and k is its text, or a descendant)."""
    if el is node:
        return k == 0 or True
    p = el
    while p is not None:
        if p is node:
            return True
        p = p.getparent()
    return False


def offset_to_xp(chapter, doc_fragment, offset, slots=None, end=False):
    """KOReader xpointer for a flat chapter offset (end=True: exclusive end of a range)."""
    slots = slots if slots is not None else _slots(chapter)
    hit = None
    for el, k, start, text in slots:
        if not text.strip():
            continue
        if (start < offset <= start + len(text)) if end else (start <= offset < start + len(text)):
            hit = (el, k, offset - start)
            break
    if hit is None:
        return None
    el, k, within = hit
    texts = _texts(el)
    index = [kk for kk, t in texts].index(k)
    segs = ['text()' if len(texts) == 1 else 'text()[%d]' % (index + 1)]
    body = _body(chapter)
    cur = el
    while cur is not body:
        parent = cur.getparent()
        if parent is None:
            return None
        same = [c for c in parent if isinstance(c.tag, str) and tag(c) == tag(cur)]
        segs.insert(0, tag(cur) if len(same) == 1 else '%s[%d]' % (tag(cur), same.index(cur) + 1))
        cur = parent
    return '/body/DocFragment[%d]/body/%s.%d' % (doc_fragment, '/'.join(segs), within)


def cfi_to_offset(chapter, cfi):
    """Flat offset for a Calibre local CFI like /2/4/108/1:259 (UTF-16 units)."""
    m = re.match(r'^(/[\d/]+?)(?::(\d+))?$', cfi or '')
    if not m:
        return None
    path, units = m.group(1), int(m.group(2) or 0)
    for start, stop, p, text in chapter.parts:
        if p != path:
            continue
        size = utf16(text)
        if units <= size:
            used = 0
            for i, ch in enumerate(text):
                if used >= units:
                    return start + i
                used += utf16(ch)
            return start + len(text)
        units -= size
    return None


def _norm(s):
    return re.sub(r'\s+', ' ', s or '').strip()


def _bare(s):
    """Text without any whitespace: readers differ on spaces at paragraph and line breaks."""
    return re.sub(r'\s+', '', s or '')


class CalibreBook:
    """A Calibre EPUB as seen by Trinity: positions converted both ways, checked by quote."""

    def __init__(self, book, epub_path):
        self.book = book  # reader_bridge.Book
        self.by_name = {c.name: c for c in book.chapters}
        self.spine = raw_spine(epub_path)
        self._slots = {}

    def slots(self, chapter):
        if chapter.index not in self._slots:
            self._slots[chapter.index] = _slots(chapter)
        return self._slots[chapter.index]

    def chapter_for_xp(self, xp):
        m = re.match(r'^/body/DocFragment\[(\d+)]', xp or '')
        if not m:
            return None, None
        n = int(m.group(1))
        name = self.spine[n - 1] if 0 < n <= len(self.spine) else None
        return self.by_name.get(name), n

    def doc_fragment(self, chapter):
        return self.spine.index(chapter.name) + 1 if chapter.name in self.spine else None

    def place(self, note):
        """(chapter, start, end) for a Trinity note, verified against its quote; None if not here."""
        chapter, _ = self.chapter_for_xp(note['pos0'])
        if chapter is None:
            return None
        s = self.slots(chapter)
        a, b = xp_to_offset(chapter, note['pos0'], s), xp_to_offset(chapter, note['pos1'], s)
        quote = note.get('text') or ''
        if a is not None and b is not None and b > a and (not quote or _bare(chapter.text[a:b]) == _bare(quote)):
            return chapter, a, b
        # Exact spot didn't verify: the quote, unique or nearest the xpointer's guess.
        hits = chapter.find_quote(quote) if quote.strip() else []
        if not hits:
            return None
        if a is None:
            return (chapter,) + hits[0] if len(hits) == 1 else None
        best = min(hits, key=lambda h: abs(h[0] - a))
        return (chapter,) + best if abs(best[0] - a) <= 200 else None

    def to_note(self, annot, origin):
        """Trinity note for a Calibre highlight, or None if it can't be expressed."""
        chapter = self.book.chapters[annot['spine_index']] if 0 <= annot.get('spine_index', -1) < len(self.book.chapters) else None
        if chapter is None or chapter.name != annot.get('spine_name', chapter.name):
            chapter = self.by_name.get(annot.get('spine_name'))
        if chapter is None:
            return None
        frag = self.doc_fragment(chapter)
        a, b = cfi_to_offset(chapter, annot.get('start_cfi')), cfi_to_offset(chapter, annot.get('end_cfi'))
        if frag is None or a is None or b is None or b <= a:
            return None
        s = self.slots(chapter)
        pos0, pos1 = offset_to_xp(chapter, frag, a, s), offset_to_xp(chapter, frag, b, s, end=True)
        if not pos0 or not pos1:
            return None
        when = _ms(annot.get('timestamp'))
        style = annot.get('style') or {}
        return {'id': id_for(pos0, pos1), 'pos0': pos0, 'pos1': pos1,
                'text': annot.get('highlighted_text') or chapter.text[a:b], 'note': annot.get('notes') or '',
                'color': style.get('which') or '', 'chapter': (annot.get('toc_family_titles') or [''])[-1],
                'created': when, 'updated': when, 'deleted': False, 'origin': origin}

    def to_annot(self, note):
        placed = self.place(note)
        if not placed:
            return None
        chapter, a, b = placed
        color = note.get('color') if note.get('color') in CALIBRE_COLORS else 'yellow'
        out = {'type': 'highlight', 'uuid': 'trinity-' + note['id'], 'timestamp': _iso(note.get('updated')),
               'highlighted_text': note.get('text') or chapter.text[a:b], 'notes': note.get('note') or '',
               'start_cfi': chapter.local_cfi(a), 'end_cfi': chapter.local_cfi(b, True),
               'spine_name': chapter.name, 'spine_index': chapter.index,
               'style': {'type': 'builtin', 'kind': 'color', 'which': color}}
        if note.get('chapter'):
            out['toc_family_titles'] = [note['chapter']]
        return out


def _ms(stamp):
    if isinstance(stamp, (int, float)):
        return int(stamp)
    try:
        return int(datetime.fromisoformat(str(stamp).replace('Z', '+00:00')).timestamp() * 1000)
    except Exception:
        return 0


def _iso(ms):
    return datetime.fromtimestamp((ms or 0) / 1000, timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z'


# ---------- the shared folder ----------

class NoteStore:
    def __init__(self, root):
        self.root = root

    def book_dir(self, doc_id):
        return os.path.join(self.root, 'annotations', doc_id)

    def doc_ids(self):
        d = os.path.join(self.root, 'annotations')
        return sorted(os.listdir(d)) if os.path.isdir(d) else []

    def _files(self, doc_id):
        d = self.book_dir(doc_id)
        if not os.path.isdir(d):
            return []
        return [os.path.join(d, f) for f in sorted(os.listdir(d))
                if f.endswith('.json') and '.sync-conflict' not in f and not f.startswith('.')]

    @staticmethod
    def _load(path):
        try:
            with open(path, encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return {}

    def read_all(self, doc_id):
        merged = {}
        for path in self._files(doc_id):
            for n in self._load(path).get('notes') or []:
                if not (n.get('id') and n.get('pos0') and n.get('pos1')):
                    continue
                old = merged.get(n['id'])
                if old is None or n.get('updated', 0) > old.get('updated', 0) or (
                        n.get('updated', 0) == old.get('updated', 0) and n.get('deleted')):
                    merged[n['id']] = n
        return merged

    def read_mine(self, doc_id, key):
        data = self._load(os.path.join(self.book_dir(doc_id), key + '.json'))
        return {n['id']: n for n in data.get('notes') or [] if n.get('id')}, set(data.get('seen') or [])

    def write_mine(self, doc_id, key, notes, seen):
        d = self.book_dir(doc_id)
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, key + '.json')
        tmp = os.path.join(d, '.' + key + '.json.tmp')
        notes = sorted(notes, key=lambda n: (n['pos0'], n.get('created', 0)))
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump({'version': 1, 'device': key, 'notes': notes, 'seen': sorted(seen)}, f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)


class Result:
    def __init__(self):
        self.added = self.updated = self.removed = self.shared = 0
        self.books = 0
        self.skipped = []
        self.unmatched = []

    def changed(self):
        return self.added + self.updated + self.removed + self.shared > 0

    def summary(self):
        s = 'Calibre highlights: %d added, %d updated, %d removed, %d shared (%d books)' % (
            self.added, self.updated, self.removed, self.shared, self.books)
        if self.skipped:
            s += '\n  Not placed (copy differs): ' + '; '.join(self.skipped[:8])
        if self.unmatched:
            s += '\n  Books not found in Calibre: %d' % len(self.unmatched)
        return s


def sync_book(store, key, doc_id, local, apply, r, now=None):
    """The readers' NotesEngine rules. local: id -> note (Calibre's live highlights).
    apply(add, update, remove) -> ids actually added."""
    now = now or int(time.time() * 1000)
    mine, seen = store.read_mine(doc_id, key)
    all_ = store.read_all(doc_id)
    for i, l in local.items():
        s, m = all_.get(i), mine.get(i)
        if s is None:
            all_[i] = l; r.shared += 1
        elif s.get('deleted') and l['updated'] > s.get('updated', 0):
            all_[i] = l; r.shared += 1
        elif m is not None and not m.get('deleted') and l['note'] != m.get('note', '') and not s.get('deleted'):
            all_[i] = dict(s, note=l['note'], updated=max(now, s.get('updated', 0) + 1)); r.shared += 1
    for i, m in mine.items():
        if not m.get('deleted') and i not in local and i in seen:
            s = all_.get(i, m)
            if not s.get('deleted'):
                all_[i] = dict(s, deleted=True, updated=max(now, s.get('updated', 0) + 1)); r.shared += 1
    add = [n for n in all_.values() if not n.get('deleted') and n['id'] not in local]
    remove = [i for i in local if all_.get(i, {}).get('deleted')]
    update = [all_[i] for i, l in local.items() if all_.get(i) and not all_[i].get('deleted') and all_[i].get('note', '') != l['note']]
    added = apply(add, update, remove) if (add or remove or update) else set()
    r.added += len(added); r.removed += len(remove); r.updated += len(update)
    for n in add:
        if n['id'] not in added:
            r.skipped.append('"%s"' % (n.get('text') or '')[:30])
    seen_now = set(local) - set(remove)
    live = seen_now | set(added)
    mine_now = [all_[i] for i in live if i in all_] + [n for n in all_.values() if n.get('deleted')]
    if {json.dumps(n, sort_keys=True) for n in mine_now} != {json.dumps(n, sort_keys=True) for n in mine.values()} or seen_now != seen:
        store.write_mine(doc_id, key, mine_now, seen_now)


# ---------- Calibre ----------

def match_books(db, store):
    """docId -> (book_id, epub_path), by Trinity's file-name ids, then by quote."""
    by_id, epubs = {}, {}
    for book_id in db.all_book_ids():
        if 'EPUB' not in (db.formats(book_id) or ()):
            continue
        path = db.format_abspath(book_id, 'EPUB')
        if not path:
            continue
        epubs[book_id] = path
        for h in doc_ids_for_name(os.path.basename(path)):
            by_id.setdefault(h, (book_id, path))
    out, rest = {}, []
    for doc in store.doc_ids():
        if doc in by_id:
            out[doc] = by_id[doc]
        else:
            rest.append(doc)
    if rest:
        out.update(_match_by_quote(store, rest, epubs, set(b for b, p in out.values())))
    return out


def _match_by_quote(store, docs, epubs, taken):
    """Books whose file name differs on the reader: find the EPUB holding their longest quotes."""
    want = {}
    for doc in docs:
        quotes = sorted({_bare(n.get('text')) for n in store.read_all(doc).values()}, key=len, reverse=True)
        quotes = [q for q in quotes if len(q) >= 20][:3]
        if quotes:
            want[doc] = quotes
    found = {}
    if not want:
        return found
    for book_id, path in epubs.items():
        if book_id in taken:
            continue
        try:
            with zipfile.ZipFile(path) as z:
                text = ' '.join(
                    re.sub(r'<[^>]+>', ' ', z.read(n).decode('utf-8', 'replace'))
                    for n in z.namelist() if n.lower().endswith(('.html', '.xhtml', '.htm')))
        except Exception:
            continue
        import html as _html
        text = _bare(_html.unescape(text))
        for doc, quotes in list(want.items()):
            if all(q in text for q in quotes):
                found[doc] = (book_id, path)
                del want[doc]
        if not want:
            break
    return found


def sync_calibre(db, folder=DEFAULT_FOLDER, prefs_id=None, load_book=None, progress=lambda s: None):
    """Two-way highlight sync between Calibre and Trinity's shared folder."""
    if load_book is None:
        try:
            from calibre_plugins.frankenboox.reader_bridge import load_book
        except ImportError:
            from reader_bridge import load_book
    r = Result()
    if not os.path.isdir(folder):
        r.skipped.append('shared folder %s not found' % folder)
        return r
    store = NoteStore(folder)
    key = device_key(prefs_id or uuidlib.uuid4().hex)
    origin = 'Calibre'
    matches = match_books(db, store)
    r.unmatched = [d for d in store.doc_ids() if d not in matches]
    for doc, (book_id, path) in sorted(matches.items(), key=lambda x: x[1][1]):
        progress('Trinity highlights: ' + os.path.basename(path))
        try:
            cb = CalibreBook(load_book(path, neo_paths=False), path)
            r.books += 1
            annots = db.annotations_map_for_book(book_id, 'EPUB', user_type='local', user='viewer').get('highlight', [])
            local, uuids = {}, {}
            for a in annots:
                if a.get('removed'):
                    continue
                n = cb.to_note(a, origin)
                if n:
                    local[n['id']] = n
                    uuids.setdefault(n['id'], []).append(a['uuid'])  # USB imports can hold doubles

            def apply(add, update, remove):
                stamp = _iso(int(time.time() * 1000))
                changes, added = [], set()
                for i in remove:
                    for u in uuids[i]:
                        changes.append({'type': 'highlight', 'uuid': u, 'removed': True, 'timestamp': stamp})
                byid = {a['uuid']: a for a in annots}
                for n in update:
                    for u in uuids[n['id']]:
                        changes.append(dict(byid[u], notes=n.get('note') or '', timestamp=stamp))
                for n in add:
                    a = cb.to_annot(n)
                    if a:
                        changes.append(a); added.add(n['id'])
                if changes:
                    db.merge_annotations_for_book(book_id, 'EPUB', changes, user_type='local', user='viewer')
                return added
            sync_book(store, key, doc, local, apply, r)
        except Exception as e:
            r.skipped.append('%s: %s' % (os.path.basename(path), e))
    return r


# ---------- reading places over KOSync (the same server the readers use) ----------

class KoSync:
    """KOReader progress-sync client. The password is never stored: only its md5, as KOSync uses."""

    def __init__(self, server, user, key, timeout=10):
        self.base, self.user, self.key, self.timeout = server.rstrip('/'), user, key, timeout

    def _call(self, method, path, body=None):
        import urllib.request, urllib.error
        req = urllib.request.Request(self.base + path, method=method,
                                     data=json.dumps(body).encode('utf-8') if body is not None else None)
        req.add_header('Accept', 'application/vnd.koreader.v1+json')
        req.add_header('x-auth-user', self.user)
        req.add_header('x-auth-key', self.key)
        if body is not None:
            req.add_header('Content-Type', 'application/json')
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                return r.status, r.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'replace')

    def auth(self):
        code, _ = self._call('GET', '/users/auth')
        if code in (200, 401):
            return code == 200
        raise IOError('Login check failed: HTTP %d' % code)

    def get(self, doc):
        code, body = self._call('GET', '/syncs/progress/' + doc)
        if code != 200:
            raise IOError("Couldn't fetch position: HTTP %d" % code)
        j = json.loads(body or '{}')
        return j if j.get('progress') else None

    def put(self, doc, progress, percentage, device, device_id):
        code, body = self._call('PUT', '/syncs/progress', {
            'document': doc, 'progress': progress, 'percentage': percentage, 'device': device, 'device_id': device_id})
        if code != 200:
            raise IOError("Couldn't send position: HTTP %d" % code)


FINISHED = 0.98  # at or past this, a book counts as finished: both sides there = in sync


def password_key(password):
    return hashlib.md5(password.encode('utf-8')).hexdigest()


def split_cfi(cfi):
    """epubcfi(/6/2/4/1:10) -> (spine index 2, '/2/4/1:10'); assertions like [id] are dropped."""
    m = re.match(r'^epubcfi\((/\d+)(/[^)]*)\)$', re.sub(r'\[[^\]]*]', '', cfi or ''))
    if not m:
        return None, None
    local = re.match(r'^(/[\d/]+(?::\d+)?)', m.group(2))
    return int(m.group(1)[1:]) // 2 - 1, local.group(1) if local else None


class Place:
    """A reading place in one Calibre book: chapter index + flat text offset (exactly comparable)."""

    def __init__(self, chapter, offset):
        self.chapter, self.offset = chapter, offset

    def key(self):
        return (self.chapter.index, self.offset)


def calibre_place(cb, cfi):
    index, local = split_cfi(cfi)
    if index is None or not local or not 0 <= index < len(cb.book.chapters):
        return None
    chapter = cb.book.chapters[index]
    off = cfi_to_offset(chapter, local)
    return Place(chapter, off) if off is not None else None


def remote_place(cb, xp):
    chapter, _ = cb.chapter_for_xp(xp)
    if chapter is None:
        return None
    off = xp_to_offset(chapter, xp, cb.slots(chapter))
    return Place(chapter, off) if off is not None else None


def place_xpointer(cb, place):
    frag = cb.doc_fragment(place.chapter)
    if frag is None:
        return None
    return offset_to_xp(place.chapter, frag, place.offset, cb.slots(place.chapter)) or \
        offset_to_xp(place.chapter, frag, place.offset, cb.slots(place.chapter), end=True)


def place_fraction(cb, place):
    """0..1 over the book's text, for KOReader's percentage display (readers recompute their own)."""
    sizes = [len(c.text) for c in cb.book.chapters]
    total = sum(sizes) or 1
    return round((sum(sizes[:place.chapter.index]) + place.offset) / total, 4)


def place_cfi(place):
    return place.chapter.full_cfi(min(place.offset, max(0, len(place.chapter.text) - 1)))


def _has_calibre_position(db, book_id, path):
    try:
        from calibre_plugins.frankenboox.reader_bridge import _viewer_sidecar_path
    except ImportError:
        from reader_bridge import _viewer_sidecar_path
    try:
        from calibre.db.constants import EBOOK_VIEWER_USER
        if list(db.get_last_read_positions(book_id, fmt='EPUB', user=EBOOK_VIEWER_USER)):
            return True
        if db.annotations_map_for_book(book_id, 'EPUB', user_type='local', user='viewer').get('last-read'):
            return True
        return os.path.exists(_viewer_sidecar_path(path))
    except Exception:
        return False


class PlaceResult:
    def __init__(self):
        self.got, self.sent, self.same = 0, 0, 0
        self.changes, self.problems = [], []

    def summary(self):
        s = 'Calibre reading places: %d moved here, %d sent, %d already in sync' % (self.got, self.sent, self.same)
        if self.changes:
            s += '\n  ' + '\n  '.join(self.changes[:12])
        if self.problems:
            s += '\n  Problems: ' + '; '.join(self.problems[:5])
        return s


def sync_places(db, ks, device_id, extra_ids=None, load_book=None, progress=lambda s: None, dry_run=False, only=None):
    """Farthest place wins between Calibre and the KOSync server, book by book, exact positions only.
    dry_run: change nothing, just list what would move. only: book ids to act on (from a dry run)."""
    if load_book is None:
        try:
            from calibre_plugins.frankenboox.reader_bridge import load_book
        except ImportError:
            from reader_bridge import load_book
    try:
        from calibre_plugins.frankenboox.library_push import calibre_position
        from calibre_plugins.frankenboox.reader_bridge import _write_sidecar_resume
    except ImportError:
        from library_push import calibre_position
        from reader_bridge import _write_sidecar_resume
    r = PlaceResult()
    extra = {}
    for doc, (book_id, path) in (extra_ids or {}).items():
        extra.setdefault(book_id, []).append(doc)
    r.plan = []
    for book_id in db.all_book_ids():
        if only is not None and book_id not in only:
            continue
        if 'EPUB' not in (db.formats(book_id) or ()):
            continue
        path = db.format_abspath(book_id, 'EPUB')
        if not path:
            continue
        ids = doc_ids_for_name(os.path.basename(path)) + [d for d in extra.get(book_id, []) if d not in doc_ids_for_name(os.path.basename(path))]
        title = db.field_for('title', book_id)
        try:
            doc, remote = ids[0], None
            for d in ids:
                remote = ks.get(d)
                if remote:
                    doc = d
                    break
            has_local = _has_calibre_position(db, book_id, path)
            if not remote and not has_local:
                continue
            progress('Reading places: ' + title)
            cb = CalibreBook(load_book(path, neo_paths=False), path)
            local = None
            if has_local:
                try:
                    local = calibre_place(cb, calibre_position(db, book_id, path)['cfi'])
                except ValueError:
                    local = None
            there = remote_place(cb, remote['progress']) if remote else None
            if local is None and there is None:
                continue
            if there is not None and local is not None and \
                    place_fraction(cb, there) >= FINISHED and place_fraction(cb, local) >= FINISHED:
                r.same += 1  # both finished: don't nudge over the last page or two
                continue
            if there is not None and (local is None or there.key() > local.key()):
                if dry_run:
                    r.plan.append(book_id); r.got += 1
                    r.changes.append('move %s to %d%% (from %s)' % (title, place_fraction(cb, there) * 100, remote.get('device') or 'another device'))
                    continue
                when = datetime.fromtimestamp(remote.get('timestamp') or time.time(), timezone.utc)
                applied, _ = _write_sidecar_resume(path, {'calibre_cfi': place_cfi(there)}, when.isoformat(),
                                                   current_position=calibre_position(db, book_id, path) if local else None)
                if applied:
                    # The library's own index too (book list progress, the content server's reader).
                    from calibre.db.constants import EBOOK_VIEWER_DEVICE, EBOOK_VIEWER_USER
                    db.set_last_read_position(book_id, 'EPUB', user=EBOOK_VIEWER_USER, device=EBOOK_VIEWER_DEVICE,
                                              cfi=place_cfi(there), epoch=when.timestamp(), pos_frac=place_fraction(cb, there))
                if applied:
                    r.got += 1
                    r.changes.append('moved %s to %d%% (from %s)' % (title, place_fraction(cb, there) * 100,
                                                                     remote.get('device') or 'another device'))
                else:
                    r.same += 1
            elif local is not None and (there is None or local.key() > there.key()):
                xp = place_xpointer(cb, local)
                if not xp:
                    r.problems.append(title + ": Calibre's place has no text to point at")
                    continue
                if dry_run:
                    r.plan.append(book_id); r.sent += 1
                    r.changes.append('send %s (%d%%)' % (title, place_fraction(cb, local) * 100))
                    continue
                ks.put(doc, xp, place_fraction(cb, local), 'Calibre', device_id)
                r.sent += 1
                r.changes.append('sent %s (%d%%)' % (title, place_fraction(cb, local) * 100))
            else:
                r.same += 1
        except Exception as e:
            r.problems.append('%s: %s' % (title, e))
    return r
