"""Bounded startup, first-use download, warmup, and signal forwarding."""
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from urllib.request import Request, urlopen

READY = Path('/tmp/decision-ready')
BASE = 'http://127.0.0.1:11434'


def request(path, data=None, timeout=3):
    req = Request(BASE + path, data=None if data is None else json.dumps(data).encode(),
                  headers={'Content-Type': 'application/json'})
    with urlopen(req, timeout=timeout) as response:
        return json.load(response)


def health():
    if not READY.exists():
        return 1
    models = request('/api/ps')['models']
    return 0 if any(m['name'] == os.environ['DECISION_MODEL'] for m in models) else 1


def manifest_checksum(path):
    # Pull stores the exact registry bytes as a blob and appends its reference
    # to the local manifest. Preserve byte-level pins, including trailing newlines.
    expected = os.environ['MODEL_MANIFEST_SHA256']
    blob = Path(os.environ['OLLAMA_MODELS']) / 'blobs' / ('sha256-' + expected)
    if not blob.exists():
        return None
    original = blob.read_bytes()
    if hashlib.sha256(original).hexdigest() != expected:
        return None
    local = json.loads(path.read_text())
    local['layers'] = [layer for layer in local['layers']
                       if layer['mediaType'] != 'application/vnd.docker.distribution.manifest.v2+json']
    return expected if local == json.loads(original) else None


def run():
    READY.unlink(missing_ok=True)
    deadline = time.monotonic() + float(os.environ.get('STARTUP_TIMEOUT', '1800'))
    server = subprocess.Popen(['ollama', 'serve'], start_new_session=True)
    def stop(signum, frame):
        raise SystemExit(128 + signum)
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    try:
        while True:
            if server.poll() is not None:
                raise RuntimeError('Ollama exited during startup')
            try:
                request('/api/tags')
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise TimeoutError('Ollama listener startup timed out')
                time.sleep(1)
        model = os.environ['DECISION_MODEL']
        registry, tag = model.split(':', 1)
        manifest = Path(os.environ['OLLAMA_MODELS']) / 'manifests/registry.ollama.ai/library' / registry / tag
        expected = os.environ['MODEL_MANIFEST_SHA256']
        if not manifest.exists() or manifest_checksum(manifest) != expected:
            print(f'Downloading pinned {model}; cache: {manifest.parent}', flush=True)
            # The CLI streams useful progress. Poll so shutdown also interrupts a pull.
            pull = subprocess.Popen(['ollama', 'pull', model], start_new_session=False)
            try:
                while pull.poll() is None:
                    if time.monotonic() >= deadline:
                        raise TimeoutError('Model download timed out')
                    time.sleep(1)
                if pull.returncode:
                    raise RuntimeError(f'Model download exited {pull.returncode}')
            finally:
                if pull.poll() is None:
                    pull.terminate()
                    pull.wait(timeout=10)
        if manifest_checksum(manifest) != expected:
            raise RuntimeError('Model tag changed upstream: manifest checksum mismatch; review the pin')
        data = json.loads(Path('/opt/decision/request.json').read_text())
        if os.environ['DECISION_DEVICE'] == 'cpu':
            # No GPU runtimes are shipped; also pin the model's default placement.
            alias = model + '-cpu'
            modelfile = Path('/tmp/Modelfile.cpu')
            modelfile.write_text(f'FROM {model}\nPARAMETER num_gpu 0\n')
            subprocess.run(['ollama', 'create', alias, '-f', str(modelfile)], check=True,
                           timeout=max(1, deadline - time.monotonic()))
            data['options'] = {'num_gpu': 0}
        answer = request('/v1/systemone', data, timeout=max(1, deadline - time.monotonic()))
        if answer['answers']['decision']['choice'] not in data['questions']['decision']['criteria']:
            raise RuntimeError('Warmup returned an invalid choice')
        placement = request('/api/ps')['models']
        matching = [m for m in placement if m['name'] == model]
        if not matching:
            raise RuntimeError('Warmup model is not loaded')
        gpu_bytes = matching[0].get('size_vram', 0)
        if os.environ['DECISION_DEVICE'] == 'cpu' and gpu_bytes:
            raise RuntimeError('CPU sample unexpectedly used GPU memory')
        if os.environ['DECISION_DEVICE'] == 'gpu' and gpu_bytes <= 0:
            raise RuntimeError('d1 did not allocate GPU memory; check NVIDIA runtime and driver')
        READY.touch()
        print(f'Ready: {model}; placement={os.environ["DECISION_DEVICE"]}; size_vram={gpu_bytes}', flush=True)
        return server.wait()
    finally:
        READY.unlink(missing_ok=True)
        if server.poll() is None:
            os.killpg(server.pid, signal.SIGTERM)
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(server.pid, signal.SIGKILL)
                server.wait()


if __name__ == '__main__':
    try:
        sys.exit(health() if sys.argv[1:] == ['health'] else run())
    except Exception as exc:
        print(f'decision-server: {exc}', file=sys.stderr, flush=True)
        sys.exit(1)
