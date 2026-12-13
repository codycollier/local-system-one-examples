FROM python:3.11.14-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
WORKDIR /opt/decision
COPY requirements.txt /opt/decision/requirements.txt
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.12.0+cpu torchvision==0.27.0+cpu
RUN pip install --no-cache-dir -r requirements.txt
ENV HF_HOME=/var/lib/huggingface CUDA_VISIBLE_DEVICES=-1 NVIDIA_VISIBLE_DEVICES=void TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 STARTUP_TIMEOUT=1800
ENV SERVER_COMMAND='["python3", "-m", "uvicorn", "app:app", "--host", "0.0.0.0", "--port", "11434", "--workers", "1"]'
COPY . /opt/decision/
COPY decision-server /usr/local/bin/decision-server
RUN chmod 755 /usr/local/bin/decision-server
VOLUME ["/var/lib/huggingface"]
EXPOSE 11434
HEALTHCHECK --interval=10s --timeout=5s --start-period=30m --retries=3 CMD ["python3", "/opt/decision/runtime.py", "health"]
ENTRYPOINT ["/usr/local/bin/decision-server"]
