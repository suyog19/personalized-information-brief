FROM python:3.14.0-slim-bookworm@sha256:d13fa0424035d290decef3d575cea23d1b7d5952cdf429df8f5542c71e961576 AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app
COPY requirements-runtime.lock ./
RUN python -m pip install --no-cache-dir --require-hashes -r requirements-runtime.lock
COPY pyproject.toml ./
COPY src ./src
RUN python -m pip install --no-cache-dir --no-deps --no-build-isolation '.[runtime,openai,iam]' \
    && useradd --uid 10001 --create-home pii
COPY migrations ./migrations
USER 10001:10001
EXPOSE 8000
ENTRYPOINT ["python", "-m", "pib.bootstrap.local_dev"]
CMD ["runtime"]
