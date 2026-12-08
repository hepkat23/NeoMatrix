import json, os, tempfile, unittest
import trinity_link as T


def note(pos0, pos1='x.9', text='quote', updated=1000, **kw):
    n = {'id': T.id_for(pos0, pos1), 'pos0': pos0, 'pos1': pos1, 'text': text, 'note': '', 'color': '',
         'chapter': '', 'created': updated, 'updated': updated, 'deleted': False, 'origin': 'test'}
    n.update(kw)
    return n


class FakeApp:
    def __init__(self, notes=()):
        self.notes = {n['id']: n for n in notes}

    def apply(self, add, update, remove):
        for i in remove:
            self.notes.pop(i)
        for n in update:
            self.notes[n['id']] = dict(self.notes[n['id']], note=n['note'])
        for n in add:
            self.notes[n['id']] = n
        return {n['id'] for n in add}


class TrinityLinkTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.store = T.NoteStore(self.dir)

    def share(self, device, notes, seen=()):
        self.store.write_mine('doc', device, notes, set(seen))

    def run_sync(self, app, now=5000):
        r = T.Result()
        T.sync_book(self.store, 'Calibre-test', 'doc', dict(app.notes), app.apply, r, now=now)
        return r

    def test_id_matches_trinity_app(self):
        # Kotlin: md5("$pos0|$pos1").take(8 bytes) as hex
        self.assertEqual(T.id_for('a', 'b'), __import__('hashlib').md5(b'a|b').hexdigest()[:16])

    def test_reader_highlight_comes_in_and_calibre_one_goes_out(self):
        reader = note('/body/DocFragment[1]/body/p/text().0')
        self.share('HiBreak', [reader], [reader['id']])
        mine = note('/body/DocFragment[2]/body/p/text().0')
        app = FakeApp([mine])
        r = self.run_sync(app)
        self.assertEqual((r.added, r.shared), (1, 1))
        self.assertIn(reader['id'], app.notes)
        self.assertIn(mine['id'], self.store.read_all('doc'))
        self.assertFalse(self.run_sync(app).changed())

    def test_delete_in_calibre_becomes_tombstone(self):
        n = note('/body/DocFragment[1]/body/p/text().0')
        self.share('HiBreak', [n], [n['id']])
        app = FakeApp()
        self.run_sync(app)
        self.run_sync(app)  # now Calibre has shown it: it counts as seen here
        app.notes.clear()
        r = self.run_sync(app, now=9000)
        self.assertEqual(r.shared, 1)
        self.assertTrue(self.store.read_all('doc')[n['id']]['deleted'])

    def test_delete_elsewhere_removes_here(self):
        n = note('/body/DocFragment[1]/body/p/text().0')
        self.share('HiBreak', [n], [n['id']])
        app = FakeApp()
        self.run_sync(app)
        self.share('HiBreak', [dict(n, deleted=True, updated=8000)], [])
        r = self.run_sync(app)
        self.assertEqual(r.removed, 1)
        self.assertEqual(app.notes, {})

    def test_never_seen_is_not_deleted(self):
        n = note('/body/DocFragment[1]/body/p/text().0')
        self.share('HiBreak', [n], [n['id']])
        app = FakeApp()
        app.apply = lambda add, update, remove: set()  # couldn't place it here
        self.run_sync(app)
        self.assertFalse(self.store.read_all('doc')[n['id']]['deleted'])

    def test_note_edit_in_calibre_is_shared(self):
        n = note('/body/DocFragment[1]/body/p/text().0')
        self.share('HiBreak', [n], [n['id']])
        app = FakeApp()
        self.run_sync(app)
        app.notes[n['id']] = dict(app.notes[n['id']], note='mine now')
        self.run_sync(app, now=9000)
        self.assertEqual(self.store.read_all('doc')[n['id']]['note'], 'mine now')

    def test_doc_ids_cover_both_unicode_spellings(self):
        ids = T.doc_ids_for_name('Café.epub')
        self.assertEqual(len(ids), 2)

    def test_whitespace_is_ignored_in_quote_checks(self):
        self.assertEqual(T._bare('dagger\nin the  flesh'), T._bare('daggerin the flesh'))


if __name__ == '__main__':
    unittest.main()
