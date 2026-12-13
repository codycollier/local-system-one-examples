# Local validation

Measured on 2026-12-13, Linux AMD64, Intel Core i7-10700KF (8 cores / 16 threads),
94.21 GiB container-visible RAM, and NVIDIA RTX 3070 (8 GiB VRAM, driver 580.196.07,
CUDA driver interface 13.0). Docker Engine 27.2.0 and Compose v2.0.1 were used locally;
Compose v2.30.0+ remains the documented supported GPU setup.

Every sample was built with only its own directory as build context. All six run the
same English cases, sequentially through Compose on `127.0.0.1:11435`, with a 60-second
request timeout. No cases or expected answers were changed in response to predictions.
Scores are observations for this small smoke dataset, not a general model ranking.

| Profile | Correct / 100 | Request errors | Grader seconds | Container memory after grading |
|---|---:|---:|---:|---|
| laya-en | 79 | 0 | 12.26 | 880.4MiB |
| laya-multi | 73 | 0 | 5.33 | 820MiB |
| tev1 | 92 | 0 | 35.51 | 1.331GiB |
| gliner | 95 | 0 | 32.18 | 2.62GiB |
| strands | 98 | 0 | 108.07 | 9.655GiB |
| d1 | 97 | 1 | 9.97 | 1.16GiB |

The d1 run returned HTTP 500 for `sentiment-06` when its upstream MLX runner
exited. Ollama reloaded the runner and subsequent cases completed. That error remains
in the full 100-case denominator, and the grader exited 1 as designed. No request was
retried or removed from the reported score. GPU inference was verified on the RTX 3070:
`/api/ps` reported `runner=mlx` and 3,836,532,032 bytes of GPU allocation. The cgroup
memory column excludes that VRAM. This pinned runtime has an observed stability limitation.
See [the request error](results/d1-errors.txt).

Memory is a single Docker cgroup usage observation after grading, not peak resident memory;
Linux file cache accounting and other host work can affect it. Model download bytes are
listed separately in [models.md](models.md). Raw category totals and incorrect IDs are in
[results/](results/). Wrong answers do not cause grader failure.

| Profile | First startup seconds | Cached restart seconds | Shutdown seconds | Exit code |
|---|---:|---:|---:|---:|
| laya-en | 26.26 | 6.19 | 0.17 | 143 |
| laya-multi | 22.31 | 6.2 | 0.5 | 143 |
| tev1 | 823.73 | 6.21 | 0.2 | 143 |
| gliner | 56.45 | 12.23 | 0.45 | 143 |
| strands | not recorded | 368.22 | 0.59 | 143 |
| d1 | 209.14 | 12.29 | 0.44 | 143 |

Startup includes download, load, warmup, and polling for Docker health. Cached restart
includes model reload. The English Laya and d1 cold checks use separate, initially empty
named volumes, removed after testing. Tev1's first download was unusually slow; its startup time includes that
network delay. Strands' first startup was observed to reach healthy, but its original
controller ended before recording a duration; the cached restart is measured explicitly.
Exit 143 is intentional signal handling: the supervisor forwards SIGTERM, waits for the
server to finish, and removes readiness. Python servers logged application shutdown complete;
Ollama runners logged cleanup. No forced SIGKILL was needed in successful shutdown checks.

Readiness is model-based: the Ollama samples perform native choice inference and inspect
`/api/ps`; all CPU Ollama models reported zero `size_vram`. Python images install CPU-only
PyTorch; GLiNER logs `device=cpu`, and Strands is started with `--device cpu` and exposes
native health details. d1 requires positive GPU allocation after real native inference.
The raw lifecycle and placement observations are in [results/lifecycle.json](results/lifecycle.json).

The recorded validation also covers:

- Eleven standard-library tests, including fixed dataset integrity, answer exclusion,
  grading denominator, malformed and unknown answers, local fake HTTP 503 and malformed
  response handling, native GLiNER translation, unsupported types, confidence preservation,
  and manifest integrity including trailing newlines and tampering.
- Tests pass on Python 3.11.14 in the built image and Python 3.14 on the host.
- Compose configuration validates with all profiles enabled; only d1 reserves a GPU.
- The d1 image's runtime and MLX archives pass the published SHA-256 checksums.
- Strands rejects a 5,000-word request instead of truncating it.
- GLiNER rejects an actual unsupported `noul` HTTP request with status 422.

Reproduce the scores using the commands in the root README, stopping each profile before
starting the next. First startup requires network access; later starts reuse the model
volume. The final check leaves the sample services stopped and model caches intact.
