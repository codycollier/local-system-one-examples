FROM ubuntu:24.04 AS download
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl zstd && rm -rf /var/lib/apt/lists/*
WORKDIR /tmp/runtime
RUN curl -fL --retry 3 https://github.com/ollama/ollama/releases/download/v0.40.22/ollama-linux-amd64.tar.zst -o base.tar.zst \
 && echo "6145ff43ff5238ad5ff4ddec271f45ab87e6f068dd6be8c288b95417e78c4bc2  base.tar.zst" | sha256sum -c - \
 && tar --zstd -xf base.tar.zst -C /usr \
 && curl -fL --retry 3 https://github.com/ollama/ollama/releases/download/v0.40.22/ollama-linux-amd64-mlx.tar.zst -o mlx.tar.zst \
 && echo "e878f4a37f7478abb5ebfb59a442f9641ac765503c0d321f5fce2a713c60467f  mlx.tar.zst" | sha256sum -c - \
 && tar --zstd -xf mlx.tar.zst -C /usr
FROM ubuntu:24.04
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates libstdc++6 libgomp1 python3 && rm -rf /var/lib/apt/lists/*
COPY --from=download /usr/bin/ollama /usr/local/bin/ollama
COPY --from=download /usr/lib/ollama /usr/local/lib/ollama
ENV NVIDIA_VISIBLE_DEVICES=all NVIDIA_DRIVER_CAPABILITIES=compute,utility
ENV DECISION_MODEL=d1:2b MODEL_MANIFEST_SHA256=a3b89e90e6a3796b9d13b7ba73e274dc66e75b225266fcb07b2b2ffcdb6948a5 DECISION_DEVICE=gpu
ENV OLLAMA_HOST=0.0.0.0:11434 OLLAMA_MODELS=/var/lib/ollama/models OLLAMA_KEEP_ALIVE=-1 OLLAMA_MAX_LOADED_MODELS=1 OLLAMA_NUM_PARALLEL=1 STARTUP_TIMEOUT=1800
WORKDIR /opt/decision
COPY runtime.py /opt/decision/runtime.py
COPY request.json /opt/decision/request.json
COPY decision-server /usr/local/bin/decision-server
RUN chmod 755 /usr/local/bin/decision-server
VOLUME ["/var/lib/ollama"]
EXPOSE 11434
HEALTHCHECK --interval=10s --timeout=5s --start-period=30m --retries=3 CMD ["python3", "/opt/decision/runtime.py", "health"]
ENTRYPOINT ["/usr/local/bin/decision-server"]
