"""Exercise the real HTTP boundary without loading a model or touching user runs."""
from datetime import timedelta
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
from tempfile import TemporaryDirectory
import threading
import time
import unittest
from unittest.mock import patch
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from fastapi import FastAPI
import uvicorn

from algamask.api import app as source
from algamask.run_store import RunStore
from algamask.showcase_api import Access, LEGACY, live, router


class ShowcaseTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        app = FastAPI(docs_url=None)
        self.app = app
        app.include_router(router)
        app.state.run_store = RunStore(Path(self.tmp.name) / 'runs.sqlite3')
        app.state.retrieval_runtime = source.state.retrieval_runtime
        self.store = app.state.run_store
        self.key = secrets.token_hex(32)
        keys = patch.dict(os.environ, ALGAMASK_DOCS_ADMIN_TOKEN=self.key)
        keys.start()
        self.addCleanup(keys.stop)
        sock = socket.socket()
        sock.bind(('127.0.0.1', 0))
        self.url = 'http://127.0.0.1:%d/docs' % sock.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(app, log_level='error', ws='none'))
        thread = threading.Thread(target=server.run, kwargs={'sockets': [sock]}, daemon=True)
        thread.start()

        def stop():
            server.should_exit = True
            thread.join(4)
            sock.close()
        self.addCleanup(stop)
        for _ in range(200):
            if server.started:
                return
            time.sleep(.01)
        self.fail('Server did not start')

    def call(self, path='/admin/state', body=None, expected=200, admin=True):
        headers = {'Authorization': 'Bearer ' + self.key} if admin else {}
        req = Request(self.url + path, json.dumps(body).encode() if body else None, headers)
        try:
            response = urlopen(req, timeout=5)
        except HTTPError as exc:
            response = exc
        with response:
            self.assertEqual(response.status, expected)
            if expected in (200, 401, 403):
                self.assertIn('no-store', response.headers['Cache-Control'])
            if response.headers.get_content_type() == 'application/json':
                return json.load(response)
            return response.read()

    def test_access(self):
        self.call('', admin=False)
        self.assertIn('page', self.call('/data', admin=False))
        self.assertEqual(self.call()['access']['mode'], 'on')
        access = Access(mode='scheduled')
        self.assertTrue(access.visible(access.start))
        self.assertFalse(access.visible(access.end))
        self.call(admin=False, expected=401)
        self.call(body={'action': 'access'}, admin=False, expected=401)
        for rev, mode in enumerate(['on', 'off', 'scheduled']):
            result = self.call(body=dict(revision=rev, action='access', access=dict(
                mode=mode, start='2020-01-01T00:00Z', end='2020-01-02T00:00Z')))
            self.assertEqual(result['visible'], mode == 'on')
            for path in ['', '/data']:
                self.call(path, expected=200 if mode == 'on' else 403, admin=False)
        self.call(body=dict(revision=3, action='access', access=dict(
            mode='scheduled', start='2028-01-01T00:00Z', end='2020-01-01T00:00Z')), expected=422)

    def test_draft_publication_and_live_data(self):
        page = self.call()['page']
        page['headline'] = 'Private draft'
        self.call(body=dict(revision=0, action='draft', page=page))
        self.call(body=dict(revision=0, action='publish', page=page), expected=409)
        self.call(body=dict(revision=1, action='access', access={'mode': 'on'}))
        before = self.call('/data', admin=False)
        self.assertNotIn('Private draft', json.dumps(before))
        self.assertNotIn('access', before)
        self.call(body=dict(revision=2, action='publish', page=page))
        with self.store.connection() as db:
            db.execute("INSERT INTO runs VALUES ('private-id','2026','ok','secret-payload')")
        after = self.call('/data?version=1', admin=False)
        self.assertEqual(after['page']['headline'], 'Private draft')
        self.assertEqual(after['live']['stats']['runs'], 1)
        self.assertNotIn('secret-payload', json.dumps(after))
        self.assertNotIn('page', self.call('/data?version=2', admin=False))
        page['sections'].pop()
        self.call(body=dict(revision=3, action='publish', page=page), expected=422)


    def test_window_and_private_status(self):
        window = Access(mode='scheduled')
        minute = timedelta(minutes=1)
        for instant in [window.start, window.start + minute, window.end - minute]:
            self.assertTrue(window.visible(instant))
        for instant in [window.start - minute, window.end, window.end + minute]:
            self.assertFalse(window.visible(instant))
        for start in ['invalid', '2027-06-10T00:00', '2027-06-15T00:00+06:00']:
            self.call(body=dict(revision=0, action='access', access=dict(
                mode='scheduled', start=start)), expected=422)
        self.call(body=dict(revision=0, action='access', access={'mode': 'off'}))
        for route in ['', '/data?version=1', '/access']:
            self.call(route, admin=False, expected=403)
        self.assertIn(b'data-mode="admin"', self.call('/admin', admin=False))

    def test_roles_and_shell(self):
        self.assertIn(b'data-mode="public"', self.call('', admin=False))
        self.assertNotIn(self.key, json.dumps(self.call('/data', admin=False)))
        self.call('/missing', expected=404)
        with patch.dict(os.environ, ALGAMASK_DOCS_ADMIN_TOKEN='short', ALGAMASK_DOCS_SUPER_ADMIN_TOKEN=''):
            self.call(expected=401)
            self.call(body=dict(revision=0, action='publish'), expected=401)
            os.environ.pop('ALGAMASK_DOCS_ADMIN_TOKEN')
            self.call(expected=401)
            os.environ['ALGAMASK_DOCS_SUPER_ADMIN_TOKEN'] = self.key
            self.assertEqual(self.call()['role'], 'SUPER_ADMIN')

    def test_archive_and_rollback_keep_private_draft(self):
        page = self.call()['page']
        original = page['headline']
        page['headline'] = 'Published second'
        self.call(body=dict(revision=0, action='publish', page=page))
        page['headline'] = 'Still private'
        self.call(body=dict(revision=1, action='draft', page=page))
        self.call(body=dict(revision=1, action='rollback', version=1), expected=409)
        self.call(body=dict(revision=2, action='rollback', version=99), expected=422)
        restored = self.call(body=dict(revision=2, action='rollback', version=1))
        self.assertEqual(restored['page'], page)
        self.assertEqual([h['version'] for h in restored['history']], [3, 2, 1])
        self.assertEqual(restored['history'][0]['restored_from'], 1)
        public = self.call('/data', admin=False)
        self.assertEqual(public['page']['headline'], original)
        self.assertNotIn('history', public)
        self.assertNotIn('Still private', json.dumps(public))
        self.call(body=dict(revision=3, action='rollback', version=2))
        self.assertEqual(self.call('/data', admin=False)['page']['headline'], 'Published second')

    def test_legacy_draft_upgrade(self):
        page = self.call()['page']
        page['sections'] = [s for s in page['sections'] if s['id'] in LEGACY]
        page['sections'][0]['body'] = 'Hand written'
        old = next(s for s in page['sections'] if s['id'] == 'problem')
        old.update(group='Pitch', body='Spirulina and chlorella can give a protein bar a grassy or fishy aftertaste. Adding dates or stronger flavourings changes sugar, energy and texture. A formulator has to decide which trade-offs deserve a kitchen trial.')
        page['sections'].insert(0, dict(id='extra-lab', group='Lab', title='Protocol', body='Private', nodes=[]))
        page['people'] = [dict(name='QA', role='Editor', email='qa@example.org')]
        self.call(body=dict(revision=0, action='draft', page=page))
        before = self.call('/data', admin=False)['page']
        first = self.call(body=dict(revision=1, action='refresh'))
        again = self.call(body=dict(revision=2, action='refresh'))
        self.assertEqual(first['page'], again['page'])
        self.assertEqual(again['version'], 1)
        self.assertEqual(again['page']['people'][0]['name'], 'QA')
        self.assertEqual(again['page']['sections'][:2], page['sections'][:2])
        self.assertNotIn(old, again['page']['sections'])
        self.assertIn('rag', [s['id'] for s in again['page']['sections']])
        self.assertEqual(before, self.call('/data', admin=False)['page'])

    def test_validation(self):
        page = self.call()['page']
        for value in ['app', 'wrong id', '<svg>', 'team']:
            section = dict(page['sections'][0], id=value)
            self.call(body=dict(revision=0, action='draft',
                                page=dict(page, sections=page['sections']+[section])), expected=422)
        person = dict(name='Example', role='QA', email='qa@example.org')
        for change in [dict(email='bad'), dict(photo='data:image/svg+xml,<svg>'),
                       dict(photo='data:image/jpeg;base64,/9j/'), dict(photo='x'*180001),
                       dict(name=''), dict(contribution='x'*501)]:
            self.call(body=dict(revision=0, action='publish',
                                page=dict(page, people=[person | change])), expected=422)
        for body, code in [(b'{', 422), (b'x'*6_000_001, 413)]:
            req = Request(self.url+'/admin/state', body, {'Authorization': 'Bearer '+self.key})
            with self.assertRaises(HTTPError) as response:
                urlopen(req, timeout=10)
            with response.exception as error:
                self.assertEqual(error.code, code)

    def test_read_only_status(self):
        runtime = self.app.state.retrieval_runtime
        with patch.object(runtime, 'get_search', side_effect=AssertionError), \
                patch.object(runtime, 'generation_provider', side_effect=AssertionError):
            snapshot = self.call('/data', admin=False)['live']
        self.assertEqual(snapshot['retrieval'], runtime.status)
        self.assertEqual(snapshot['retrievalPolicy'], runtime.settings.retrieval_policy)
        manifest = runtime.settings.index_path / 'manifest.json'
        if manifest.exists():
            metadata = json.loads(manifest.read_text('utf8'))
            self.assertEqual(snapshot['notes'], metadata['count'])
            self.assertEqual(snapshot['dataset'], metadata['dataset_version'])
            self.assertEqual(snapshot['index'], metadata['index_version'])
        with self.store.connection() as db:
            db.execute('''INSERT INTO jobs VALUES
                ('test','private-key','hash','private-input','2026','2026','completed',1,'test',0,NULL,'{}')''')
        observed = self.call('/data', admin=False)['live']
        self.assertEqual(observed['stats']['jobs'], {'completed': 1})
        self.assertNotIn('private-', json.dumps(observed))
        del self.app.state.retrieval_runtime
        del self.app.state.run_store
        degraded = live(self.app)
        self.assertIsNone(degraded['stats'])
        self.assertIsNone(degraded['notes'])
        self.assertEqual(degraded['retrieval'], 'Unknown')

    def test_frontend_routes(self):
        root = Path(__file__).resolve().parents[1]
        rules = json.loads((root / "vercel.json").read_text())["rewrites"]
        flutter = (root / "apps/flutter/lib/main.dart").read_text("utf8")
        for route in ["/docs", "/docs/admin"]:
            self.assertIn(dict(source=route, destination="/index.html"), rules)
            self.assertIn(f"path == '{route}'", flutter)
        self.assertIn("query: Uri.base.query", flutter)
        self.assertIn("fragment: Uri.base.fragment", flutter)
        self.assertIn("target.origin != Uri.base.origin", flutter)
        self.assertEqual(source.docs_url, "/api/docs")
        self.assertEqual(source.openapi_url, "/openapi.json")
        self.assertNotIn("/docs/admin/state", source.openapi()["paths"])

    @unittest.skipUnless(os.getenv("ALGAMASK_TEST_DOCS_BROWSER") == "1", "requires Chrome and playwright-core")
    def test_reader_and_editor_in_chrome(self):
        env = dict(os.environ, GUIDE_URL=self.url, GUIDE_KEY=self.key)
        subprocess.run(["node", str(Path(__file__).with_name("showcase_browser.cjs"))],
                       env=env, check=True, timeout=100)
