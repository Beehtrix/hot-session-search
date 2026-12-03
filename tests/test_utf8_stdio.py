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
    (root / (name + '.jsonl')).write_text(json.dumps(line, ensure_ascii=False) + '\n', encoding='utf-8')


class Utf8StdioTest(unittest.TestCase):
    """Windows pipes use the locale code page. Simulate it with ascii on stdin/stdout."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        tmp = Path(self.tmp.name)
        (tmp / 'roots').mkdir()
        (tmp / 'db').mkdir()
        now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        write_session(tmp / 'roots', 'fixture-session', 'обсудим память сессий и поиск \U0001F680', now)
        env = {k: v for k, v in os.environ.items() if k not in ('PYTHONUTF8', 'PYTHONIOENCODING')}
        env.update(HOTMEM_DB=str(tmp / 'db' / 'hotmem.db'), HOTMEM_ROOTS=str(tmp / 'roots'),
                   HOME=str(tmp), USERPROFILE=str(tmp), PYTHONUTF8='0', PYTHONIOENCODING='ascii')
        self.env = env
        self.run_cli('ingest')

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *args, stdin=None):
        return subprocess.run([sys.executable, str(HOTMEM), *args], input=stdin, env=self.env,
                              capture_output=True)

    def test_search_emoji_output_is_utf8(self):
        r = self.run_cli('search', 'память')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('\U0001F680', r.stdout.decode('utf-8'))

    def test_hook_reads_utf8_prompt(self):
        payload = json.dumps({'prompt': 'обсудим память сессий и поиск', 'session_id': 's1'}, ensure_ascii=False)
        r = self.run_cli('hook', stdin=payload.encode('utf-8'))
        self.assertEqual(r.returncode, 0)
        ctx = json.loads(r.stdout.decode('utf-8'))['hookSpecificOutput']['additionalContext']
        self.assertIn('fixture-session', ctx)


if __name__ == '__main__':
    unittest.main()
