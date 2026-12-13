# Local decision models

Six independently copyable Linux AMD64 Docker samples classify short requests through
`POST /v1/systemone`. No host Ollama installation is needed. Each directory in
[docker/](docker/) contains its entire build context, runtime, request, and instructions.

See also [Local System One](https://localsystemone.com/).

| Directory / Compose profile | Model | Publisher | Device | Inference |
|---|---|---|---|---|
| [laya-en](docker/laya-en/) | [laya:421m-english-bf16](https://ollama.com/library/laya:421m-english-bf16) | [Convai Innovations](https://convaiinnovations.com/) | CPU | Ollama 0.40.22 |
| [laya-multi](docker/laya-multi/) | [laya:322m-multilingual-bf16](https://ollama.com/library/laya:322m-multilingual-bf16) | [Convai Innovations](https://convaiinnovations.com/) | CPU | Ollama 0.40.22 |
| [tev1](docker/tev1/) | [tev1:0.8b-q8_0](https://ollama.com/library/tev1:0.8b-q8_0) | [Together AI](https://www.together.ai/) | CPU | Ollama 0.40.22 |
| [gliner](docker/gliner/) | [fastino/GLiNER2.5-Decide](https://huggingface.co/fastino/GLiNER2.5-Decide) | [Fastino Labs](https://fastino.ai/) | CPU | PyTorch + GLiNER2 native classification |
| [strands](docker/strands/) | [StrandsAgents/strands-decider-2B-qwen3.5-v1-2610](https://huggingface.co/StrandsAgents/strands-decider-2B-qwen3.5-v1-2610) | [Strands Agents](https://strandsagents.com/) / [AWS](https://aws.amazon.com/) | CPU | Upstream Strands server |
| [d1](docker/d1/) | [d1:2b](https://ollama.com/library/d1:2b) | [Liquid AI](https://www.liquid.ai/) | NVIDIA GPU | Ollama 0.40.22 + MLX CUDA |

Start with English Laya for a compact English example. Multilingual Laya accepts other
languages; the benchmark here is English. Tev1 supplies an alternative quantized CPU
model. GLiNER demonstrates native classification behind a small choice adapter; Strands
serves the upstream typed decision API. d1 demonstrates NVIDIA inference. See
[model pins and licenses](docs/models.md) and [local measurements](docs/validation.md).

Build and run English Laya directly from its directory:

```sh
docker build --platform linux/amd64 -t decision-laya-en docker/laya-en
docker run -d --name decision-laya-en \
  -p 127.0.0.1:11435:11434 \
  -v decision-laya-en-models:/var/lib/ollama decision-laya-en
```

Use the same commands with another sample's name and cache path. Python samples use
`/var/lib/huggingface`; d1 also needs `--gpus all`. Each sample README has exact commands.
Model weights download on first startup and remain in the named volume. Download and
warmup have a 1,800 second deadline, configurable with `-e STARTUP_TIMEOUT=3600`.
Readiness requires model loading and warmup; a listening Ollama port alone is insufficient.

```sh
docker inspect --format '{{.State.Health.Status}}' decision-laya-en
docker logs -f decision-laya-en
curl --fail http://127.0.0.1:11435/v1/systemone \
  -H 'Content-Type: application/json' --data-binary @docker/laya-en/request.json
```

Wait for `healthy` before grading. Ollama also exposes `GET /api/ps` for placement and
`GET /api/tags` for cached tags; the Python servers expose `GET /health`. The startup log
includes device placement. CPU Ollama images omit GPU runtime directories, hide GPU devices,
and create a `<source-tag>-cpu` alias with `num_gpu 0`. The native source tag is used in the
shared request examples. Both run on CPU in these images.

The native choice body is:

```json
{
  "model": "laya:421m-english-bf16",
  "state": "I was charged twice.",
  "questions": {
    "decision": {
      "type": "choice",
      "instructions": "Which team should handle this?",
      "criteria": {
        "billing": "Charges, invoices, and refunds",
        "technical": "Software errors and login problems"
      }
    }
  }
}
```

The selected label appears at `answers.decision.choice`. Ollama and Strands also support
native `noul` and `score` questions; consult the
[Ollama System One API](https://docs.ollama.com/api/systemone) and
[Strands Decider documentation](https://github.com/strands-labs/strands-decider) for those
shapes. The GLiNER adapter accepts text state and **choice only**, returning HTTP 422 for
unsupported types. It passes descriptions as native `labels`, instructions as `prompt`,
and returns native confidence unchanged. It does not synthesize a probability distribution.
Strands refuses prompts exceeding its checkpoint's context window. Keep requests short;
Laya English has a 512-token window, including state, instructions, and choices.

The separate [Compose demo](compose/README.md) reuses those build contexts:

```sh
docker compose -f compose/compose.yaml --profile laya-en up -d --build laya-en
docker compose -f compose/compose.yaml --profile laya-en logs -f laya-en
python3 bin/grade-decisions.py
```

Run **one profile at a time**: each publishes `127.0.0.1:11435`. Stop the current service
before selecting another. For example:

```sh
docker compose -f compose/compose.yaml --profile laya-en stop laya-en
docker compose -f compose/compose.yaml --profile tev1 up -d --build tev1
python3 bin/grade-decisions.py --model tev1:0.8b-q8_0
```

The grader requires Python 3.11+ and no packages. It sends exactly one sequential choice
request for each of the 100 fixed [cases](share/decisions.json), with 20 cases each for
support routing, priority, intent, sentiment, and explicit rules. Expected labels stay
local. This small, readable smoke benchmark is not a general accuracy ranking. Inputs and
answers are fixed across models; no accuracy threshold is imposed.

```sh
python3 bin/grade-decisions.py --url http://127.0.0.1:11435 \
  --model laya:421m-english-bf16 --cases share/decisions.json --timeout 60
python3 -m unittest discover -s tests -v
```

Defaults resolve the bundled data relative to the script, use English Laya, and allow
60 seconds per request. Output includes overall accuracy, category totals, incorrect IDs,
and request errors. Errors count against all 100 cases. Invalid data exits 2; request or
response errors exit 1; ordinary wrong predictions exit 0.

For d1, install a CUDA 13-capable NVIDIA driver (580.196.07 was tested) and the
[NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html).
Configure the Docker runtime with `sudo nvidia-ctk runtime configure --runtime=docker`,
then restart Docker. Verify `nvidia-smi` on the host and inside a CUDA container before
starting d1. Use Docker Engine 19.03+ and Compose v2.30.0+ for this repository's supported
GPU setup; device reservations are documented by
[Docker](https://docs.docker.com/compose/how-tos/gpu-support/). Only the d1 profile reserves
a GPU. See [d1 instructions](docker/d1/README.md).

Stop or remove containers while keeping downloads:

```sh
docker stop decision-laya-en
docker rm decision-laya-en
docker compose -f compose/compose.yaml --profile tev1 down
```

To deliberately delete downloaded models, remove the direct sample's named volume with
`docker volume rm decision-laya-en-models`, or run Compose `down --volumes` with all
profiles enabled. Removing volumes requires fresh downloads next time. Images contain
runtimes only; executable entrypoints are in `/usr/local/bin`, application modules in
`/opt/decision`, and model caches in `/var/lib`.
