# CPU extraction adapted from mist-models/next-docker; upstream notices retained.
FROM ollama/ollama:0.40.22 AS upstream
FROM ubuntu:24.04
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates libstdc++6 libgomp1 python3 && rm -rf /var/lib/apt/lists/*
COPY --from=upstream /usr/bin/ollama /usr/local/bin/ollama
COPY --from=upstream /usr/lib/ollama/*.so* /usr/local/lib/ollama/
COPY --from=upstream /usr/lib/ollama/llama-server /usr/local/lib/ollama/
COPY --from=upstream /usr/lib/ollama/*LICENSE /usr/lib/ollama/*NOTICE /usr/local/lib/ollama/
ENV OLLAMA_VULKAN=0 CUDA_VISIBLE_DEVICES=-1 HIP_VISIBLE_DEVICES=-1 NVIDIA_VISIBLE_DEVICES=void
ENV DECISION_MODEL=laya:421m-english-bf16 MODEL_MANIFEST_SHA256=1f196b378202837961e8856ceeb36af8b03c4b6158f6b02f15cc2b0a99b65e5a DECISION_DEVICE=cpu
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
