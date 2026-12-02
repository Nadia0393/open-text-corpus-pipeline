import pytest

from open_text_corpus_pipeline.silver.near_dedup import (
    BANDS,
    NUM_PERM,
    band_keys,
    candidate_pairs,
    estimated_similarity,
    minhash_signature,
)

BASE = " ".join(f"word{i}" for i in range(200))
NEAR = " ".join(f"word{i}" for i in range(199)) + " changed"
UNRELATED = " ".join(f"other{i}" for i in range(200))


def test_signature_has_expected_length():
    assert len(minhash_signature(BASE)) == NUM_PERM


def test_same_text_gives_same_signature():
    assert minhash_signature(BASE) == minhash_signature(BASE)


def test_identical_documents_have_similarity_one():
    sig = minhash_signature(BASE)
    assert estimated_similarity(sig, sig) == 1.0


def test_band_keys_returns_one_key_per_band():
    assert len(band_keys(minhash_signature(BASE))) == BANDS


def test_band_keys_rejects_wrong_length():
    with pytest.raises(ValueError):
        band_keys([1, 2, 3])


def test_near_duplicate_is_candidate_pair():
    sigs = {"a": minhash_signature(BASE), "b": minhash_signature(NEAR)}
    assert ("a", "b") in candidate_pairs(sigs)


def test_unrelated_documents_are_not_candidates():
    sigs = {"a": minhash_signature(BASE), "c": minhash_signature(UNRELATED)}
    assert candidate_pairs(sigs) == set()


def test_similarity_separates_near_duplicate_from_unrelated():
    base = minhash_signature(BASE)
    assert estimated_similarity(base, minhash_signature(NEAR)) >= 0.8
    assert estimated_similarity(base, minhash_signature(UNRELATED)) < 0.2