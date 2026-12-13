# Model and runtime pins

Model downloads are separate from runtime images and measured process memory. Sizes below
are registry/Hub file bytes (decimal GB), not RAM requirements. Python snapshots may also
include tokenizer, configuration, documentation, and evaluation files.

| Sample | Pinned checkpoint | Weight download | Model license |
|---|---|---:|---|
| laya-en | `laya:421m-english-bf16`; manifest `1f196b378202837961e8856ceeb36af8b03c4b6158f6b02f15cc2b0a99b65e5a` | 0.844 GB | Apache-2.0 |
| laya-multi | `laya:322m-multilingual-bf16`; manifest `c1242e4a83f0e1cb58f0f191a65bbc5d3306fae274d152b8229ec574999d465d` | 0.658 GB | Apache-2.0 |
| tev1 | `tev1:0.8b-q8_0`; manifest `abc31fdb0bf52506cc47091145ac19c4cfb509b73a6841789324f9e32200c099` | 0.834 GB | Apache-2.0 weights; MIT training code notice |
| d1 | `d1:2b`; manifest `a3b89e90e6a3796b9d13b7ba73e274dc66e75b225266fcb07b2b2ffcdb6948a5` | 3.854 GB | LFM Open License v1.0 |
| gliner | Hub revision `9d1bfb848cd16d93ee56ccbc59cd92bf0f284d90` | 1.946 GB | Apache-2.0 |
| strands | Hub revision `4d27d8d7edcfd6616806c8684e20e2673684e283` | 0.214 GB | Apache-2.0 |

Strands additionally loads [Qwen/Qwen3.5-2B-Base](https://huggingface.co/Qwen/Qwen3.5-2B-Base) at
`b1485b2fa6dfa1287294f269f5fb618e03d52d7c` (about 4.57 GB including tokenizer and
configuration; Apache-2.0). The pinned checkpoint's provenance records this revision,
which upstream `load()` honors. `serve.py` checks it before starting the upstream server.
GLiNER's published checkpoint file is about 1.95 GB despite its smaller active encoder.
See [validation](validation.md) for actual memory, accuracy, and timings on this host.

All Ollama samples pin 0.40.22. CPU runtime extraction copies the executable, top-level
shared libraries, llama-server, and upstream LICENSE/NOTICE files. It omits accelerator
subdirectories. The d1 Dockerfile verifies both upstream release archives:

| Archive | SHA-256 |
|---|---|
| `ollama-linux-amd64.tar.zst` | `6145ff43ff5238ad5ff4ddec271f45ab87e6f068dd6be8c288b95417e78c4bc2` |
| `ollama-linux-amd64-mlx.tar.zst` | `e878f4a37f7478abb5ebfb59a442f9641ac765503c0d321f5fce2a713c60467f` |

Ollama uses the MIT license; third-party runtime notices remain in the image. Python
samples install CPU-only PyTorch 2.12.0 and torchvision 0.27.0, followed by fully pinned
requirements. Application code uses GLiNER2 2.2.0 or Strands Decider 0.4.0. Docker base
images use explicit release tags; OS package security updates are resolved at build time.
Ollama startup validates the pinned source manifest after downloading and refuses tag drift;
Ollama verifies content-addressed weight blobs during pulls. Pin updates require review.

Model publishers: [Convai Innovations](https://convaiinnovations.com/) (Laya),
[Together AI](https://www.together.ai/) (Tev1), [Fastino Labs](https://fastino.ai/) (GLiNER),
[Strands Agents](https://strandsagents.com/) / [AWS](https://aws.amazon.com/) (Strands),
and [Liquid AI](https://www.liquid.ai/) (d1).

Upstream references and license sources:

- [Laya model card](https://ollama.com/library/laya:421m-english-bf16) and [multilingual tag](https://ollama.com/library/laya:322m-multilingual-bf16).
- [Tev1 packages](https://ollama.com/library/tev1/tags) and [Q8 model details](https://ollama.com/library/tev1:0.8b-q8_0).
- [GLiNER2.5-Decide card](https://huggingface.co/fastino/GLiNER2.5-Decide): additional CPU model options include its multilingual and 1B variants.
- [Pinned GLiNER snapshot](https://huggingface.co/fastino/GLiNER2.5-Decide/tree/9d1bfb848cd16d93ee56ccbc59cd92bf0f284d90) and [native GLiNER2 runtime](https://github.com/fastino-ai/GLiNER2).
- [Strands upstream examples](https://github.com/strands-labs/strands-decider) and [pinned model](https://huggingface.co/StrandsAgents/strands-decider-2B-qwen3.5-v1-2610): larger and newer models have separate resource needs.
- [Pinned Strands snapshot](https://huggingface.co/StrandsAgents/strands-decider-2B-qwen3.5-v1-2610/tree/4d27d8d7edcfd6616806c8684e20e2673684e283) and [base-model snapshot](https://huggingface.co/Qwen/Qwen3.5-2B-Base/tree/b1485b2fa6dfa1287294f269f5fb618e03d52d7c).
- [d1 2B model and license](https://ollama.com/library/d1:2b); the LFM Open License is distinct from Apache-2.0.
- [Ollama 0.40.22 release assets and checksums](https://github.com/ollama/ollama/releases/tag/v0.40.22).
- [CPU extraction inspiration](https://github.com/codycollier/mist-models/tree/main/next-docker).
