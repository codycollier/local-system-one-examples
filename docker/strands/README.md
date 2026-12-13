# strands

Model: [StrandsAgents/strands-decider-2B-qwen3.5-v1-2610](https://huggingface.co/StrandsAgents/strands-decider-2B-qwen3.5-v1-2610).
Linux AMD64; CPU. Publisher: [Strands Agents](https://strandsagents.com/),
part of [AWS](https://aws.amazon.com/).
Runtime and API: [Strands Decider](https://github.com/strands-labs/strands-decider).

Copy this directory anywhere; builds require no neighboring files. From this directory:

```sh
docker build --platform linux/amd64 -t decision-strands .
docker run -d --name decision-strands \
  -p 127.0.0.1:11435:11434 \
  -v decision-strands-models:/var/lib/huggingface decision-strands
docker logs -f decision-strands
docker inspect --format '{{.State.Health.Status}}' decision-strands
curl --fail http://127.0.0.1:11435/v1/systemone \
  -H 'Content-Type: application/json' --data-binary @request.json
```

Wait for `healthy`. Startup downloads pinned weights, loads and warms the model, and
exits on failure or after 1,800 seconds. Override with `-e STARTUP_TIMEOUT=3600` if needed.
Named volumes reuse downloads on subsequent starts. The readiness check runs every ten
seconds. `docker stop decision-strands` forwards shutdown to the inference server.

```sh
docker stop decision-strands
docker rm decision-strands
# Optional: delete the downloaded weights.
docker volume rm decision-strands-models
```

CPU-only PyTorch wheels are installed before the pinned Python requirements. The model
revision is fixed in the application source. One worker owns the model and inference is
serialized. `GET /health` describes readiness and placement. Model license: Apache-2.0.

The fixed Hub snapshot is passed as a local checkpoint to the upstream
`strands-decider serve --device cpu` command. This pins v1 without its unsupported CLI `--revision` flag.
The upstream `fit_window` tokenizes without truncation and rejects oversized requests.
Native `choice`, `noul`, and `score` questions are supported.
