# gliner

Model: [fastino/GLiNER2.5-Decide](https://huggingface.co/fastino/GLiNER2.5-Decide)
from [Fastino Labs](https://fastino.ai/). Linux AMD64; CPU.
Native classifier: [GLiNER2](https://github.com/fastino-ai/GLiNER2).

Copy this directory anywhere; builds require no neighboring files. From this directory:

```sh
docker build --platform linux/amd64 -t decision-gliner .
docker run -d --name decision-gliner \
  -p 127.0.0.1:11435:11434 \
  -v decision-gliner-models:/var/lib/huggingface decision-gliner
docker logs -f decision-gliner
docker inspect --format '{{.State.Health.Status}}' decision-gliner
curl --fail http://127.0.0.1:11435/v1/systemone \
  -H 'Content-Type: application/json' --data-binary @request.json
```

Wait for `healthy`. Startup downloads pinned weights, loads and warms the model, and
exits on failure or after 1,800 seconds. Override with `-e STARTUP_TIMEOUT=3600` if needed.
Named volumes reuse downloads on subsequent starts. The readiness check runs every ten
seconds. `docker stop decision-gliner` forwards shutdown to the inference server.

```sh
docker stop decision-gliner
docker rm decision-gliner
# Optional: delete the downloaded weights.
docker volume rm decision-gliner-models
```

CPU-only PyTorch wheels are installed before the pinned Python requirements. The model
revision is fixed in the application source. One worker owns the model and inference is
serialized. `GET /health` describes readiness and placement. Model license: Apache-2.0.

`POST /v1/systemone` accepts text state and choice questions only; unsupported question
types return HTTP 422. Described criteria map directly to native labels and question
instructions map to the native prompt. Confidence is returned unchanged, without a
synthetic probability distribution. The model loads once at startup.
