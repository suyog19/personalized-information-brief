FROM python:3.11-slim-bookworm@sha256:8a00ecb83ed9d0864dfd102a1bdb2067fda907ceb30bb86d09da9ee558b19590
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /workspace
COPY requirements-runtime.lock requirements-test.lock ./
RUN python -m pip install --no-cache-dir --require-hashes -r requirements-runtime.lock -r requirements-test.lock
COPY pyproject.toml ./
COPY src ./src
RUN python -m pip install --no-deps --no-build-isolation . && useradd --uid 10001 --create-home pii-test
COPY migrations ./migrations
COPY scripts ./scripts
COPY tests ./tests
COPY pib-app/dist ./pib-app/dist
COPY fingerprint.json ./fingerprint.json
COPY compose.test.yaml ./compose.test.yaml
USER 10001:10001
ENTRYPOINT ["python", "-m", "scripts.test_stack_probe"]
CMD ["serve"]
