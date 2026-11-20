FROM python:3.11-slim-bookworm@sha256:8a00ecb83ed9d0864dfd102a1bdb2067fda907ceb30bb86d09da9ee558b19590 AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app
COPY requirements-runtime.lock ./
RUN python -m pip install --no-cache-dir --require-hashes -r requirements-runtime.lock
COPY pyproject.toml ./
COPY src ./src
RUN python -m pip install --no-cache-dir --no-deps --no-build-isolation '.[runtime,openai,iam]' \
    && useradd --uid 10001 --create-home pii
COPY migrations ./migrations
COPY evals/capstone-demo ./evals/capstone-demo
USER 10001:10001
EXPOSE 8000
ENTRYPOINT ["python", "-m", "pib.bootstrap.local_dev"]
CMD ["runtime"]
