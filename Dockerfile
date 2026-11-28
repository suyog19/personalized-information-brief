# Ask My Knowledge: official BAAI/bge-small-en-v1.5 ONNX weights (MIT), pinned by
# repository commit and verified by SHA-256. Fetched at build time only; the runtime
# never downloads models or calls a provider.
FROM python:3.11-slim-bookworm@sha256:8a00ecb83ed9d0864dfd102a1bdb2067fda907ceb30bb86d09da9ee558b19590 AS library-model
ARG BGE_REVISION=5c38ec7c405ec4b44b94cc5a9bb96e735b38267a
RUN python -c "import hashlib, os, urllib.request; \
base = 'https://huggingface.co/BAAI/bge-small-en-v1.5/resolve/' + os.environ['BGE_REVISION'] + '/'; \
files = {'onnx/model.onnx': ('model.onnx', '828e1496d7fabb79cfa4dcd84fa38625c0d3d21da474a00f08db0f559940cf35'), \
'tokenizer.json': ('tokenizer.json', 'd241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66')}; \
os.makedirs('/opt/pib/models/bge-small-en-v1.5'); \
[(urllib.request.urlretrieve(base + src, '/opt/pib/models/bge-small-en-v1.5/' + name), \
  hashlib.sha256(open('/opt/pib/models/bge-small-en-v1.5/' + name, 'rb').read()).hexdigest() == digest or exit('digest mismatch: ' + name)) \
 for src, (name, digest) in files.items()]"
# Search reranking: official cross-encoder/ms-marco-MiniLM-L6-v2 ONNX weights
# (Apache-2.0), pinned and verified the same way. Same tokenizer file as above.
ARG RERANKER_REVISION=233902d25c440f23af6f7d6e94d2946bac0bee0a
RUN python -c "import hashlib, os, urllib.request; \
base = 'https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2/resolve/' + os.environ['RERANKER_REVISION'] + '/'; \
files = {'onnx/model.onnx': ('model.onnx', '5d3e70fd0c9ff14b9b5169a51e957b7a9c74897afd0a35ce4bd318150c1d4d4a'), \
'tokenizer.json': ('tokenizer.json', 'd241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66')}; \
os.makedirs('/opt/pib/models/ms-marco-MiniLM-L6-v2'); \
[(urllib.request.urlretrieve(base + src, '/opt/pib/models/ms-marco-MiniLM-L6-v2/' + name), \
  hashlib.sha256(open('/opt/pib/models/ms-marco-MiniLM-L6-v2/' + name, 'rb').read()).hexdigest() == digest or exit('digest mismatch: ' + name)) \
 for src, (name, digest) in files.items()]"

FROM python:3.11-slim-bookworm@sha256:8a00ecb83ed9d0864dfd102a1bdb2067fda907ceb30bb86d09da9ee558b19590 AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app
COPY requirements-runtime.lock ./
RUN python -m pip install --no-cache-dir --require-hashes -r requirements-runtime.lock
COPY pyproject.toml ./
COPY src ./src
RUN python -m pip install --no-cache-dir --no-deps --no-build-isolation '.[runtime,openai,iam]' \
    && useradd --uid 10001 --create-home pii
COPY --from=library-model /opt/pib/models /opt/pib/models
COPY migrations ./migrations
COPY evals/capstone-demo ./evals/capstone-demo
USER 10001:10001
EXPOSE 8000
ENTRYPOINT ["python", "-m", "pib.bootstrap.local_dev"]
CMD ["runtime"]
