# laya-multi

Model: [laya:322m-multilingual-bf16](https://ollama.com/library/laya:322m-multilingual-bf16)
from [Convai Innovations](https://convaiinnovations.com/). Linux AMD64; CPU.
Model license: Apache-2.0. [Laya project](https://laya.convaiinnovations.com/).

Copy this directory anywhere; builds require no neighboring files. From this directory:

```sh
docker build --platform linux/amd64 -t decision-laya-multi .
docker run -d --name decision-laya-multi \
  -p 127.0.0.1:11435:11434 \
  -v decision-laya-multi-models:/var/lib/ollama decision-laya-multi
docker logs -f decision-laya-multi
docker inspect --format '{{.State.Health.Status}}' decision-laya-multi
curl --fail http://127.0.0.1:11435/v1/systemone \
  -H 'Content-Type: application/json' --data-binary @request.json
```

Wait for `healthy`. Startup downloads pinned weights, loads and warms the model, and
exits on failure or after 1,800 seconds. Override with `-e STARTUP_TIMEOUT=3600` if needed.
Named volumes reuse downloads on subsequent starts. The readiness check runs every ten
seconds. `docker stop decision-laya-multi` forwards shutdown to the inference server.

```sh
docker stop decision-laya-multi
docker rm decision-laya-multi
# Optional: delete the downloaded weights.
docker volume rm decision-laya-multi-models
```

Ollama 0.40.22 runs with only its CPU libraries. GPU runtime directories are omitted,
GPU devices hidden, and an additional `<source-tag>-cpu` alias uses `num_gpu 0`.
Readiness performs real choice inference and checks zero GPU allocation. The source model
manifest is pinned in the Dockerfile; startup refuses an upstream tag change.
Upstream runtime LICENSE and NOTICE files are retained under `/usr/local/lib/ollama`.
CPU extraction was adapted from [mist-models/next-docker](https://github.com/codycollier/mist-models/tree/main/next-docker).
See the [Ollama release](https://github.com/ollama/ollama/releases/tag/v0.40.22)
and [System One API](https://docs.ollama.com/api/systemone).
