# PIB PostgreSQL: the existing pinned Alpine (musl) image plus pgvector.
# Staying on the same base keeps the collation provider and data-directory
# layout of existing pii-local-dev-postgres-data volumes unchanged.
ARG POSTGRES_IMAGE=postgres:17.6-alpine@sha256:ef257d85f76e48da1c64832459b59fcaba1a4dac97bf5d7450c77753542eee94
FROM ${POSTGRES_IMAGE}

ARG PGVECTOR_VERSION=0.8.7
ARG PGVECTOR_COMMIT=f37c13f68b57d2c3472b2214fbcff699d6d34876

# OPTFLAGS="" avoids -march=native so the image runs on any amd64 host,
# including Apple Silicon emulation. with_llvm=no skips JIT bitcode.
RUN set -eux; \
    apk add --no-cache --virtual .pgvector-build git build-base; \
    git clone --quiet --branch "v${PGVECTOR_VERSION}" --depth 1 \
        https://github.com/pgvector/pgvector.git /tmp/pgvector; \
    test "$(git -C /tmp/pgvector rev-parse HEAD)" = "${PGVECTOR_COMMIT}"; \
    make -C /tmp/pgvector OPTFLAGS="" with_llvm=no; \
    make -C /tmp/pgvector OPTFLAGS="" with_llvm=no install; \
    rm -rf /tmp/pgvector; \
    apk del .pgvector-build; \
    test -f "$(pg_config --sharedir)/extension/vector.control"

LABEL org.opencontainers.image.title="pii-postgres" \
      pib.pgvector.version="${PGVECTOR_VERSION}" \
      pib.pgvector.commit="${PGVECTOR_COMMIT}"
