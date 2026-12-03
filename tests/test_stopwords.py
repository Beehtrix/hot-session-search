import datetime
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HOTMEM = Path(__file__).resolve().parent.parent / 'hotmem.py'


def write_session(root, name, text, ts):
    line = {'type': 'user', 'sessionId': name, 'timestamp': ts, 'message': {'role': 'user', 'content': text}}
    (root / (name + '.jsonl')).write_text(json.dumps(line) + '\n', encoding='utf-8')


class StopwordSearchTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        tmp = Path(self.tmp.name)
        (tmp / 'roots').mkdir()
        (tmp / 'db').mkdir()
        now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        write_session(tmp / 'roots', 'kube', 'how do we deploy the kubernetes cluster with CI', now)
        write_session(tmp / 'roots', 'form', 'please fix the contact form validation', now)
        self.env = dict(os.environ, HOTMEM_DB=str(tmp / 'db' / 'hotmem.db'), HOTMEM_ROOTS=str(tmp / 'roots'),
                        HOME=str(tmp), USERPROFILE=str(tmp))
        self.run_cli('ingest')

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *args, stdin=None):
        return subprocess.run([sys.executable, str(HOTMEM), *args], input=stdin, env=self.env,
                              capture_output=True, text=True).stdout

    def test_cli_ignores_stopwords(self):
        out = self.run_cli('search', 'what is the status of the kubernetes thing')
        self.assertIn('kubernetes', out)
        self.assertNotIn('contact form', out)

    def test_hook_ignores_stopwords(self):
        out = self.run_cli('hook', stdin=json.dumps({'prompt': 'deploy the kubernetes cluster', 'session_id': 's1'}))
        self.assertIn('kubernetes', out)
        self.assertNotIn('contact form', out)

    def test_only_stopwords_still_searches(self):
        out = self.run_cli('search', 'the with this')
        self.assertIn('hot search', out)
        self.assertNotIn('nothing found', out)


if __name__ == '__main__':
    unittest.main()
