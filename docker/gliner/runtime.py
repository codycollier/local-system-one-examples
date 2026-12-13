"""Supervise model startup with a deadline and forward shutdown signals."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from urllib.request import urlopen

READY = Path('/tmp/decision-ready')


def healthy():
    with urlopen('http://127.0.0.1:11434/health', timeout=3) as response:
        return response.status == 200 and bool(json.load(response))


def main():
    if sys.argv[1:] == ['health']:
        return 0 if READY.exists() and healthy() else 1
    READY.unlink(missing_ok=True)
    command = json.loads(os.environ['SERVER_COMMAND'])
    server = subprocess.Popen(command, start_new_session=True)
    def stop(signum, frame):
        raise SystemExit(128 + signum)
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    try:
        deadline = time.monotonic() + float(os.environ.get('STARTUP_TIMEOUT', '1800'))
        while server.poll() is None:
            try:
                if healthy():
                    READY.touch()
                    print('Ready: native CPU inference server', flush=True)
                    return server.wait()
            except OSError:
                pass
            if time.monotonic() >= deadline:
                raise TimeoutError('Model startup timed out')
            time.sleep(1)
        raise RuntimeError(f'Inference server exited during startup: {server.returncode}')
    finally:
        READY.unlink(missing_ok=True)
        if server.poll() is None:
            os.killpg(server.pid, signal.SIGTERM)
            try:
                server.wait(timeout=15)
            except subprocess.TimeoutExpired:
                os.killpg(server.pid, signal.SIGKILL)
                server.wait()


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as exc:
        print(f'decision-server: {exc}', file=sys.stderr, flush=True)
        sys.exit(1)
