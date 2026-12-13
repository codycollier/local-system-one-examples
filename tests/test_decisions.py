"""Contract tests; no weights, Docker, or third-party packages required."""
from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
import copy
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


grader = load('grader', 'bin/grade-decisions.py')
adapter = load('adapter', 'docker/gliner/adapter.py')


class DatasetTests(unittest.TestCase):
    def setUp(self):
        self.cases = json.loads((ROOT / 'share/decisions.json').read_text())

    def test_integrity(self):
        self.assertEqual(len(grader.validate_cases(self.cases)), 100)
        self.assertEqual(set(Counter(c['category'] for c in self.cases).values()), {20})
        self.assertTrue(all(len(c['state'].split()) < 50 for c in self.cases))

    def test_invalid_data(self):
        for mutate in [lambda c: c.pop(), lambda c: c[0].update(expected='unknown'),
                       lambda c: c[1].update(id=c[0]['id']), lambda c: c[0].update(choices=[]),
                       lambda c: c[0].update(category='other'), lambda c: c[0].update(state='')]:
            cases = copy.deepcopy(self.cases)
            mutate(cases)
            with self.subTest(mutate=mutate), self.assertRaises(ValueError):
                grader.validate_cases(cases)

    def test_answers_never_sent(self):
        request = grader.build_request(self.cases[0], 'test')
        self.assertEqual(set(request), {'model', 'state', 'questions'})
        self.assertEqual(request['questions']['decision']['criteria'], self.cases[0]['choices'])
        self.assertNotIn('expected', json.dumps(request))

    def test_grade_errors_keep_full_denominator(self):
        outcomes = [c['expected'] for c in self.cases]
        outcomes[0] = None
        outcomes[1] = 'technical'
        result = grader.grade(self.cases, outcomes)
        self.assertEqual((result['correct'], result['total'], result['errors']), (98, 100, 1))
        self.assertEqual(result['incorrect'], [('support_routing-02', 'billing', 'technical')])

    def test_parse_malformed_and_unknown(self):
        for data in [None, [], {}, {'answers': []}, {'answers': {'decision': {}}},
                     {'answers': {'decision': {'type': 'choice', 'choice': 'alien'}}},
                     {'answers': {'decision': {'type': 'choice', 'choice': []}}}]:
            with self.subTest(data=data), self.assertRaises(ValueError):
                grader.parse_response(data, self.cases[0]['choices'])
        self.assertEqual(grader.parse_response({'answers': {'decision': {
            'type': 'choice', 'choice': 'billing'}}}, self.cases[0]['choices']), 'billing')


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.data = {'model': 'model', 'state': 'A bill arrived.', 'questions': {'decision': {
            'type': 'choice', 'instructions': 'Which team?',
            'criteria': {'billing': 'Invoices and payments', 'technical': 'Software errors'}}}}

    def test_preserves_instructions_descriptions_and_native_confidence(self):
        state, tasks = adapter.translate(self.data, 'model')
        self.assertEqual(state, self.data['state'])
        self.assertEqual(tasks['decision'], {'labels': self.data['questions']['decision']['criteria'],
                                             'prompt': 'Which team?', 'multi_label': False})
        result = adapter.format_response({'decision': {'label': 'billing', 'confidence': .73}}, tasks, 'model')
        self.assertEqual(result['answers']['decision'], {'type': 'choice', 'choice': 'billing', 'confidence': .73})
        self.assertNotIn('probabilities', result['answers']['decision'])

    def test_reject_unsupported_types(self):
        for kind in ['noul', 'score', 'text', None]:
            self.data['questions']['decision']['type'] = kind
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, 'only choice'):
                adapter.translate(self.data, 'model')

    def test_bad_native_response(self):
        _, tasks = adapter.translate(self.data, 'model')
        for native in [None, [], {'decision': []}, {'decision': {'label': []}}]:
            with self.subTest(native=native), self.assertRaises(ValueError):
                adapter.format_response(native, tasks, 'model')
        for item in [{'label': 'unknown', 'confidence': .7}, {'label': 'billing'},
                     {'label': 'billing', 'confidence': float('nan')},
                     {'label': 'billing', 'confidence': True}]:
            with self.subTest(item=item), self.assertRaises(ValueError):
                adapter.format_response({'decision': item}, tasks, 'model')


class ManifestTests(unittest.TestCase):
    def test_registry_bytes_survive_local_metadata_and_newlines(self):
        runtime = load('ollama_runtime', 'docker/d1/runtime.py')
        source = {'schemaVersion': 2, 'layers': [{'mediaType': 'model', 'digest': 'sha256:abc'}]}
        for suffix in ['', '\n']:
            original = (json.dumps(source, separators=(',', ':')) + suffix).encode()
            digest = hashlib.sha256(original).hexdigest()
            local = copy.deepcopy(source)
            local['layers'].append({'mediaType': 'application/vnd.docker.distribution.manifest.v2+json', 'digest': 'sha256:' + digest})
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                (root / 'blobs').mkdir()
                blob = root / 'blobs' / ('sha256-' + digest)
                blob.write_bytes(original)
                manifest = root / 'manifest'
                manifest.write_text(json.dumps(local))
                with patch.dict(os.environ, OLLAMA_MODELS=directory, MODEL_MANIFEST_SHA256=digest):
                    self.assertEqual(runtime.manifest_checksum(manifest), digest)
                    local['layers'][0]['digest'] = 'sha256:changed'
                    manifest.write_text(json.dumps(local))
                    self.assertIsNone(runtime.manifest_checksum(manifest))
                    blob.write_bytes(b'corrupt')
                    self.assertIsNone(runtime.manifest_checksum(manifest))


class HttpTests(unittest.TestCase):
    def test_fake_server_success_wrong_predictions_and_failures(self):
        cases = json.loads((ROOT / 'share/decisions.json').read_text())
        class Handler(BaseHTTPRequestHandler):
            mode = 'correct'
            requests = []
            def log_message(self, *args):
                pass
            def do_POST(self):
                data = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                self.requests.append(data)
                if self.path != '/v1/systemone':
                    self.send_error(404)
                    return
                if self.mode == 'http_error':
                    self.send_error(503)
                    return
                case = cases[(len(self.requests) - 1) % 100]
                choices = list(case['choices'])
                label = case['expected'] if self.mode == 'correct' else next(c for c in choices if c != case['expected'])
                body = (b'not json' if self.mode == 'malformed' else json.dumps({
                    'answers': {'decision': {'type': 'choice', 'choice': label}}}).encode())
                self.send_response(200)
                self.end_headers()
                self.wfile.write(body)
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            for mode, code, score in [('correct', 0, '100/100'), ('wrong', 0, '0/100'),
                                      ('http_error', 1, '0/100'), ('malformed', 1, '0/100')]:
                Handler.mode = mode
                out, err = io.StringIO(), io.StringIO()
                with redirect_stdout(out), redirect_stderr(err):
                    actual = grader.main(['--url', f'http://127.0.0.1:{server.server_port}'])
                self.assertEqual(actual, code)
                self.assertIn('Accuracy: ' + score, out.getvalue())
                self.assertEqual(len(Handler.requests) % 100, 0)
                self.assertTrue(all('expected' not in req for req in Handler.requests))
        finally:
            server.shutdown()
            server.server_close()
            thread.join()

    def test_invalid_dataset_exits_before_http(self):
        with redirect_stderr(io.StringIO()):
            self.assertEqual(grader.main(['--cases', '/does-not-exist']), 2)


if __name__ == '__main__':
    unittest.main()
