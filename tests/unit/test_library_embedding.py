"""Local embedding: tokenizer rules with a tiny vocabulary, plus optional parity checks.

The parity checks run only where the pinned model files exist (PIB_LIBRARY_MODEL_DIR)
and, for the tokenizer, where the reference `tokenizers` package is installed. They make
no network or provider calls.
"""

import json
import os
import random
from pathlib import Path

import pytest

from pib.adapters.embedding.wordpiece import WordPieceTokenizer

MODEL_DIR = Path(os.environ.get("PIB_LIBRARY_MODEL_DIR", "/opt/pib/models/bge-small-en-v1.5"))
VOCAB = {
    t: i
    for i, t in enumerate(
        [
            "[PAD]",
            "[UNK]",
            "[CLS]",
            "[SEP]",
            "[MASK]",
            "renew",
            "##al",
            "price",
            ",",
            "cafe",
            "a",
            "!",
            "日",
            "本",
            "sigma",
            "σ",
            "[",
            "]",
            "cls",
        ]
    )
}


def ids_to_tokens(tokenizer: WordPieceTokenizer, ids: list[int]) -> list[str]:
    inverse = {v: k for k, v in tokenizer.vocabulary.items()}
    return [inverse[i] for i in ids]


def test_wordpiece_rules():
    tokenizer = WordPieceTokenizer(VOCAB)
    tokens = lambda text: ids_to_tokens(tokenizer, tokenizer.encode(text))  # noqa: E731
    assert tokens("Renewal PRICE,") == ["[CLS]", "renew", "##al", "price", ",", "[SEP]"]
    assert tokens("Café") == ["[CLS]", "cafe", "[SEP]"]  # accents stripped, lowercased
    assert tokens("日本") == ["[CLS]", "日", "本", "[SEP]"]  # CJK split per character
    assert tokens("xyz renewal") == ["[CLS]", "[UNK]", "renew", "##al", "[SEP]"]
    assert tokens("Σ") == ["[CLS]", "σ", "[SEP]"]  # no final-sigma context rule
    # Special-token text inside a document stays ordinary text.
    assert tokens("[CLS]") == ["[CLS]", "[", "cls", "]", "[SEP]"]
    assert tokens("\x00​ a\x07!") == ["[CLS]", "a", "!", "[SEP]"]
    long = tokenizer.encode(" ".join(["price"] * 2000))
    assert len(long) == 512 and long[0] == VOCAB["[CLS]"] and long[-1] == VOCAB["[SEP]"]


requires_model = pytest.mark.skipif(
    not (MODEL_DIR / "model.onnx").exists(), reason="pinned BGE model files not present"
)


@requires_model
def test_tokenizer_matches_reference_on_every_code_point_and_random_text():
    reference_module = pytest.importorskip("tokenizers")
    reference = reference_module.Tokenizer.from_file(str(MODEL_DIR / "tokenizer.json"))
    reference.enable_truncation(512)
    mine = WordPieceTokenizer.from_file(MODEL_DIR / "tokenizer.json")
    differing = [
        c
        for c in range(0x110000)
        if not 0xD800 <= c <= 0xDFFF
        and reference.encode(f"a{chr(c)}b").ids != mine.encode(f"a{chr(c)}b")
    ]
    assert differing == []
    rng = random.Random(47)
    pools = [
        range(32, 127),
        range(160, 0x250),
        range(0x300, 0x370),
        range(0x400, 0x500),
        range(0x3040, 0x30FF),
        range(0x4E00, 0x4F00),
        range(0x1F300, 0x1F400),
        range(0x0600, 0x06FF),
        range(0x10000, 0x30000),
        range(0, 32),
    ]
    for _ in range(2000):
        text = "".join(
            chr(rng.choice(rng.choice(pools))) if rng.random() < 0.85 else rng.choice(" \n\t")
            for _ in range(rng.randint(1, 400))
        )
        assert reference.encode(text).ids == mine.encode(text)


@pytest.mark.parametrize("spec", ["bge-small", "bge-base"])
def test_embedder_returns_unit_vectors_and_ranks_relevant_passages(spec):
    from pib.adapters.embedding.bge_onnx import MODELS, BgeOnnxEmbedder

    pinned = MODELS[spec]
    if not (pinned.directory / "model.onnx").exists():
        pytest.skip("pinned BGE model files not present")
    embedder = BgeOnnxEmbedder(spec=spec)
    assert (embedder.model, embedder.dimensions) == (pinned.name, pinned.dimensions)
    passages = [
        "Customers churn when the renewal price rises above ten percent.",
        "The onboarding checklist has seven steps.",
    ]
    vectors = embedder.embed_passages(passages)
    assert [len(v) for v in vectors] == [pinned.dimensions] * 2
    assert all(abs(sum(x * x for x in v) - 1) < 1e-4 for v in vectors)
    query = embedder.embed_query("why do customers leave?")
    scores = [sum(a * b for a, b in zip(query, v, strict=True)) for v in vectors]
    assert scores[0] > scores[1]


def test_embedder_refuses_files_that_do_not_match_pinned_digests(tmp_path):
    from pib.adapters.embedding.bge_onnx import BgeOnnxEmbedder, EmbeddingUnavailable

    (tmp_path / "model.onnx").write_bytes(b"not the model")
    (tmp_path / "tokenizer.json").write_text(json.dumps({}))
    with pytest.raises(EmbeddingUnavailable):
        BgeOnnxEmbedder(tmp_path)
    with pytest.raises(EmbeddingUnavailable):
        BgeOnnxEmbedder(tmp_path / "missing")
    with pytest.raises(EmbeddingUnavailable):
        BgeOnnxEmbedder(tmp_path, spec="bge-small")
    with pytest.raises(EmbeddingUnavailable):
        BgeOnnxEmbedder(tmp_path, spec="unknown")


def test_bge_small_stays_the_default_and_both_models_share_the_pinned_tokenizer():
    from pib.adapters.embedding.bge_onnx import DEFAULT_MODEL, MODELS

    assert DEFAULT_MODEL == "bge-small"
    assert MODELS["bge-base"].dimensions == 768 and MODELS["bge-small"].dimensions == 384
    assert MODELS["bge-base"].tokenizer_sha256 == MODELS["bge-small"].tokenizer_sha256


def test_pairs_are_framed_with_segments_and_only_the_passage_is_cut():
    tokenizer = WordPieceTokenizer(VOCAB)
    ids, segments = tokenizer.encode_pair("price", "renewal price", max_tokens=6)
    cls, sep = tokenizer.cls, tokenizer.sep
    assert ids[0] == cls and ids.count(sep) == 2 and len(ids) == 6
    assert segments == [0, 0, 0, 1, 1, 1]
    assert ids[: ids.index(sep) + 1] == [cls, VOCAB["price"], sep]


def test_reranker_scores_the_answering_passage_higher():
    from pib.adapters.embedding.cross_encoder_onnx import DEFAULT_DIRECTORY, CrossEncoderReranker

    if not (DEFAULT_DIRECTORY / "model.onnx").exists():
        pytest.skip("pinned reranker files not present")
    scores = CrossEncoderReranker().score(
        "How many days notice is needed to terminate?",
        [
            "Either party may terminate this agreement with thirty days written notice.",
            "The office plants are watered every Monday.",
        ],
    )
    assert scores[0] > scores[1]
