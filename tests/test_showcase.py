"""Exercise the real HTTP boundary without loading a model or touching user runs."""
import json
import os
from pathlib import Path
import secrets
import socket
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
from algamask.showcase_api import Access, router


class ShowcaseTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        app = FastAPI(docs_url=None)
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

