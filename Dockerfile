# syntax=docker/dockerfile:1
FROM python:3.12-slim AS model
RUN pip install --no-cache-dir onnx==1.24.0 numpy==2.5.5
# multilingual-e5-small (MIT licence), pinned by checksum
ADD --checksum=sha256:f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193 https://huggingface.co/Xenova/multilingual-e5-small/resolve/main/onnx/model_quantized.onnx /src/model_quantized.onnx
ADD --checksum=sha256:0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39 https://huggingface.co/Xenova/multilingual-e5-small/resolve/main/tokenizer.json /src/tokenizer.json
COPY scripts/slim_model.py /slim_model.py
RUN python /slim_model.py /src /model

FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-spa && rm -rf /var/lib/apt/lists/*
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --from=model /model ./model
COPY app ./app
COPY seed ./seed
RUN useradd --system app
USER app
ENV PYTHONUNBUFFERED=1 MALLOC_ARENA_MAX=2
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
