"""Local BAAI BGE v1.5 embeddings with ONNX Runtime. No network, no provider.

Two pinned English models are known. `bge-small` (384 dimensions) is the default and
the only one in the image: `bge-base` (768) was measured on 24 November 2026 and not
adopted (see evals/library-retrieval/README.md); using it needs its files added to the
image and PIB_LIBRARY_EMBEDDING_MODEL=bge-base. Vectors from different models are
stored side by side, re-embedded in the background and never compared.
"""

import hashlib
import os
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pib.adapters.embedding.wordpiece import WordPieceTokenizer


@dataclass(frozen=True)
class ModelSpec:
    name: str
    # Hugging Face commit of the official repository; files are verified by SHA-256.
    revision: str
    model_sha256: str
    tokenizer_sha256: str
    dimensions: int
    directory: Path


# Both models share the same tokenizer file (identical SHA-256) and pool [CLS].
_TOKENIZER_SHA256 = "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66"
MODELS = {
    "bge-small": ModelSpec(
        "BAAI/bge-small-en-v1.5",
        "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a",
        "828e1496d7fabb79cfa4dcd84fa38625c0d3d21da474a00f08db0f559940cf35",
        _TOKENIZER_SHA256,
        384,
        Path("/opt/pib/models/bge-small-en-v1.5"),
    ),
    "bge-base": ModelSpec(
        "BAAI/bge-base-en-v1.5",
        "a5beb1e3e68b9ab74eb54cfd186867f64f240e1a",
        "9bc579acdba21c253c62a9bf866891355a63ffa3442b52c8a37d75b2ccb91848",
        _TOKENIZER_SHA256,
        768,
        Path("/opt/pib/models/bge-base-en-v1.5"),
    ),
}
DEFAULT_MODEL = "bge-small"
# BGE v1.5 retrieval instruction for short queries; passages are embedded without it.
QUERY_INSTRUCTION = "Represent this sentence for searching relevant passages: "
BATCH = 16


class EmbeddingUnavailable(Exception):
    pass


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while block := stream.read(1 << 20):
            digest.update(block)
    return digest.hexdigest()


class BgeOnnxEmbedder:
    def __init__(
        self, directory: Path | None = None, *, spec: str = DEFAULT_MODEL, threads: int = 2
    ) -> None:
        if spec not in MODELS:
            raise EmbeddingUnavailable("Unknown embedding model")
        pinned = MODELS[spec]
        self.model, self.model_revision = pinned.name, pinned.revision
        self.dimensions = pinned.dimensions
        directory = directory or pinned.directory
        model_path, tokenizer_path = directory / "model.onnx", directory / "tokenizer.json"
        try:
            if (
                _sha256(model_path) != pinned.model_sha256
                or _sha256(tokenizer_path) != pinned.tokenizer_sha256
            ):
                raise EmbeddingUnavailable("Embedding model files do not match the pinned digests")
            import numpy
            import onnxruntime  # type: ignore[import-untyped]
        except (OSError, ImportError) as error:
            raise EmbeddingUnavailable("Embedding model unavailable") from error
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = threads
        options.inter_op_num_threads = 1
        options.log_severity_level = 3
        self._numpy = numpy
        self._session = onnxruntime.InferenceSession(
            str(model_path), sess_options=options, providers=["CPUExecutionProvider"]
        )
        self._inputs = {i.name for i in self._session.get_inputs()}
        self._tokenizer = WordPieceTokenizer.from_file(tokenizer_path)
        self._lock = threading.Lock()

    @classmethod
    def configured(cls) -> "BgeOnnxEmbedder":
        spec = os.environ.get("PIB_LIBRARY_EMBEDDING_MODEL", DEFAULT_MODEL)
        directory = os.environ.get("PIB_LIBRARY_MODEL_DIR")
        return cls(Path(directory) if directory else None, spec=spec)

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for start in range(0, len(texts), BATCH):
            vectors.extend(self._embed(texts[start : start + BATCH]))
        return vectors

    def embed_query(self, text: str) -> list[float]:
        return self._embed([QUERY_INSTRUCTION + text])[0]

    def _embed(self, texts: list[str]) -> list[list[float]]:
        np = self._numpy
        encoded = [self._tokenizer.encode(text) for text in texts]
        width = max(len(ids) for ids in encoded)
        ids = np.full((len(encoded), width), self._tokenizer.pad, dtype=np.int64)
        mask = np.zeros((len(encoded), width), dtype=np.int64)
        for row, values in enumerate(encoded):
            ids[row, : len(values)] = values
            mask[row, : len(values)] = 1
        feeds: dict[str, Any] = {"input_ids": ids, "attention_mask": mask}
        if "token_type_ids" in self._inputs:
            feeds["token_type_ids"] = np.zeros_like(ids)
        with self._lock:
            hidden = self._session.run(None, feeds)[0]
        cls = hidden[:, 0, :]  # BGE pools the [CLS] token (1_Pooling/config.json).
        norms = np.linalg.norm(cls, axis=1, keepdims=True)
        normalized = cls / np.maximum(norms, 1e-12)
        return [[float(value) for value in vector] for vector in normalized]
