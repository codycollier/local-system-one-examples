# d1

Model: [d1:2b](https://ollama.com/library/d1:2b)
from [Liquid AI](https://www.liquid.ai/). Linux AMD64; NVIDIA GPU.

Copy this directory anywhere; builds require no neighboring files. From this directory:

```sh
docker build --platform linux/amd64 -t decision-d1 .
docker run -d --name decision-d1 --gpus all \
  -p 127.0.0.1:11435:11434 \
  -v decision-d1-models:/var/lib/ollama decision-d1
docker logs -f decision-d1
docker inspect --format '{{.State.Health.Status}}' decision-d1
curl --fail http://127.0.0.1:11435/v1/systemone \
  -H 'Content-Type: application/json' --data-binary @request.json
```

Wait for `healthy`. Startup downloads pinned weights, loads and warms the model, and
exits on failure or after 1,800 seconds. Override with `-e STARTUP_TIMEOUT=3600` if needed.
Named volumes reuse downloads on subsequent starts. The readiness check runs every ten
seconds. `docker stop decision-d1` forwards shutdown to the inference server.

```sh
docker stop decision-d1
docker rm decision-d1
# Optional: delete the downloaded weights.
docker volume rm decision-d1-models
```

Install the [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html)
and a CUDA 13-capable NVIDIA host driver first
(the bundled MLX runtime is `mlx_cuda_v13`; driver 580.196.07 was tested).
Run `sudo nvidia-ctk runtime configure --runtime=docker`, restart Docker, and verify
`nvidia-smi`. The image installs Ollama 0.40.22's Linux AMD64 runtime and MLX CUDA archives,
verifying their release SHA-256 checksums. It exposes NVIDIA `compute,utility` capabilities.
Startup requires positive GPU allocation in `/api/ps`; CPU fallback fails readiness.
The separate Compose demo requires Compose v2.30.0+ for the supported GPU setup.
Model license: [LFM Open License v1.0](https://ollama.com/library/d1:2b); runtime:
MIT plus retained third-party notices. See the
[Ollama release](https://github.com/ollama/ollama/releases/tag/v0.40.22)
and [System One API](https://docs.ollama.com/api/systemone).

Local validation on an RTX 3070 attempted all 100 requests with 97 correct answers and
one HTTP 500 caused by an upstream MLX runner crash; Ollama reloaded the runner. The
reported score includes that error. See the [repository validation report](../../docs/validation.md)
for details (available in the full repository).
