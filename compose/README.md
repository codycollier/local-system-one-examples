# Compose demo

From the repository root, select exactly one profile:

```sh
docker compose -f compose/compose.yaml --profile laya-en up -d --build laya-en
docker compose -f compose/compose.yaml --profile laya-en ps
docker compose -f compose/compose.yaml --profile laya-en logs -f laya-en
```

Profiles: `laya-en`, `laya-multi`, `tev1`, `gliner`, `strands`, `d1`. All publish only
`127.0.0.1:11435` and have separate persistent named volumes. Build contexts point to
complete standalone samples in `../docker/`. Wait for `healthy` before sending requests.

Stop the active profile before starting another:

```sh
docker compose -f compose/compose.yaml --profile laya-en stop laya-en
docker compose -f compose/compose.yaml --profile gliner up -d --build gliner
python3 bin/grade-decisions.py --model fastino/GLiNER2.5-Decide
```

Use Compose v2.30.0+ with a working [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html)
for `d1`; it alone reserves one NVIDIA GPU.
Other profiles work with Compose v2.0.1+ and Docker Engine 19.03+.
`STARTUP_TIMEOUT` defaults to 1,800 seconds in each image. To adjust it, add an environment
override to the selected service. The readiness start period is 30 minutes; the runtime
itself exits at the startup deadline if download, load, or warmup fails.

See Docker's [profiles](https://docs.docker.com/compose/how-tos/profiles/)
and [GPU support](https://docs.docker.com/compose/how-tos/gpu-support/) documentation.

`docker compose -f compose/compose.yaml --profile '*' down` removes this demo's containers
and network, retaining cached weights. Append `--volumes` to delete all demo model caches.
