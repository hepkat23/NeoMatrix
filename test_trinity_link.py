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


class KoSyncClientTest(unittest.TestCase):
    def setUp(self):
        import threading
        from http.server import BaseHTTPRequestHandler, HTTPServer
        store = self.store = {}
        class H(BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def _send(self, code, obj):
                b = json.dumps(obj).encode(); self.send_response(code); self.end_headers(); self.wfile.write(b)
            def do_GET(self):
                if self.headers['x-auth-key'] != T.password_key('pw'):
                    return self._send(401, {'message': 'Unauthorized'})
                if self.path == '/users/auth':
                    return self._send(200, {'authorized': 'OK'})
                self._send(200, store.get(self.path.rsplit('/', 1)[1], {}))
            def do_PUT(self):
                b = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                store[b['document']] = b; self._send(200, {'timestamp': 1})
        self.srv = HTTPServer(('127.0.0.1', 0), H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.base = 'http://127.0.0.1:%d' % self.srv.server_address[1]

    def tearDown(self):
        self.srv.shutdown(); self.srv.server_close()

    def test_login_and_round_trip(self):
        ks = T.KoSync(self.base, 'me', T.password_key('pw'))
        self.assertTrue(ks.auth())
        self.assertFalse(T.KoSync(self.base, 'me', T.password_key('wrong')).auth())
        self.assertIsNone(ks.get('doc'))
        ks.put('doc', '/body/DocFragment[2]/body/p[3]/text().5', 0.25, 'Calibre', 'ABC')
        got = ks.get('doc')
        self.assertEqual((got['progress'], got['percentage'], got['device']), ('/body/DocFragment[2]/body/p[3]/text().5', 0.25, 'Calibre'))

    def test_password_is_hashed_like_koreader(self):
        self.assertEqual(T.password_key('pw'), __import__('hashlib').md5(b'pw').hexdigest())

    def test_split_cfi(self):
        self.assertEqual(T.split_cfi('epubcfi(/6/2/4/1:10)'), (2, '/2/4/1:10'))
        self.assertEqual(T.split_cfi('epubcfi(/4[ch1]/2/4[x]/1:3)'), (1, '/2/4/1:3'))
        self.assertEqual(T.split_cfi('nonsense'), (None, None))
