"""Local cross-encoder reranking with ONNX Runtime. No network, no provider.

cross-encoder/ms-marco-MiniLM-L6-v2 (Apache-2.0) reads a question and a passage
together and returns one relevance score; higher is more relevant. Scores are only
compared with each other for the same question. It uses the same pinned WordPiece
tokenizer file as the embedding model.
"""

import hashlib
import os
import threading
from pathlib import Path
from typing import Any

from pib.adapters.embedding.bge_onnx import EmbeddingUnavailable
from pib.adapters.embedding.wordpiece import WordPieceTokenizer

MODEL = "cross-encoder/ms-marco-MiniLM-L6-v2"
# Hugging Face commit of the official repository; files are verified by SHA-256.
MODEL_REVISION = "233902d25c440f23af6f7d6e94d2946bac0bee0a"
MODEL_SHA256 = "5d3e70fd0c9ff14b9b5169a51e957b7a9c74897afd0a35ce4bd318150c1d4d4a"
TOKENIZER_SHA256 = "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66"
DEFAULT_DIRECTORY = Path("/opt/pib/models/ms-marco-MiniLM-L6-v2")
BATCH = 8


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while block := stream.read(1 << 20):
            digest.update(block)
    return digest.hexdigest()


class CrossEncoderReranker:
    model = MODEL
    model_revision = MODEL_REVISION

    def __init__(self, directory: Path = DEFAULT_DIRECTORY, *, threads: int = 2) -> None:
        model_path, tokenizer_path = directory / "model.onnx", directory / "tokenizer.json"
        try:
            if _sha256(model_path) != MODEL_SHA256 or _sha256(tokenizer_path) != TOKENIZER_SHA256:
                raise EmbeddingUnavailable("Reranker files do not match the pinned digests")
            import numpy
            import onnxruntime  # type: ignore[import-untyped]
        except (OSError, ImportError) as error:
            raise EmbeddingUnavailable("Reranker unavailable") from error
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
    def configured(cls) -> "CrossEncoderReranker":
        return cls(Path(os.environ.get("PIB_LIBRARY_RERANKER_DIR", str(DEFAULT_DIRECTORY))))

    def score(self, question: str, passages: list[str]) -> list[float]:
        scores: list[float] = []
        for start in range(0, len(passages), BATCH):
            scores.extend(self._score(question, passages[start : start + BATCH]))
        return scores

    def _score(self, question: str, passages: list[str]) -> list[float]:
        np = self._numpy
        pairs = [self._tokenizer.encode_pair(question, p) for p in passages]
        width = max(len(ids) for ids, _ in pairs)
        ids = np.full((len(pairs), width), self._tokenizer.pad, dtype=np.int64)
        types = np.zeros((len(pairs), width), dtype=np.int64)
        mask = np.zeros((len(pairs), width), dtype=np.int64)
        for row, (values, segments) in enumerate(pairs):
            ids[row, : len(values)] = values
            types[row, : len(segments)] = segments
            mask[row, : len(values)] = 1
        feeds: dict[str, Any] = {"input_ids": ids, "attention_mask": mask}
        if "token_type_ids" in self._inputs:
            feeds["token_type_ids"] = types
        with self._lock:
            logits = self._session.run(None, feeds)[0]
        return [float(value) for value in logits.reshape(len(pairs), -1)[:, 0]]
