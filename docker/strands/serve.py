"""Download a fixed checkpoint, then use the upstream CPU server unchanged."""
import json
import os
from pathlib import Path
from huggingface_hub import snapshot_download

MODEL = 'StrandsAgents/strands-decider-2B-qwen3.5-v1-2610'
REVISION = '4d27d8d7edcfd6616806c8684e20e2673684e283'
BASE_REVISION = 'b1485b2fa6dfa1287294f269f5fb618e03d52d7c'

path = snapshot_download(MODEL, revision=REVISION)
provenance = json.loads((Path(path) / 'provenance.json').read_text())
if provenance.get('base_model_revision') != BASE_REVISION:
    raise RuntimeError('Unexpected base-model revision in pinned checkpoint')
# Upstream load() reads this exact revision from the checkpoint provenance.
# A local snapshot pins v1, whose CLI does not accept --revision. Its native
# fit_window rejects a prompt longer than the checkpoint's context window.
os.execvp('strands-decider', ['strands-decider', 'serve', path,
          '--device', 'cpu', '--host', '0.0.0.0', '--port', '11434',
          '--model-name', MODEL, '--max-concurrency', '1'])
