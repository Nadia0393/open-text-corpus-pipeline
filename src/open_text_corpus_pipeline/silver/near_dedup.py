"""Near-duplicate detection: MinHash signatures, LSH banding, and verification."""

from collections import defaultdict
from itertools import combinations

from datasketch import MinHash

NUM_PERM = 128
BANDS = 16
ROWS = 8
VERIFY_THRESHOLD = 0.8


def minhash_signature(text: str, num_perm: int = NUM_PERM) -> list[int]:
    """Return a MinHash signature of the document's distinct words."""
    m = MinHash(num_perm=num_perm)
    for word in set(text.split()):
        m.update(word.encode("utf-8"))
    return [int(v) for v in m.hashvalues]


def band_keys(signature: list[int], bands: int = BANDS, rows: int = ROWS) -> list[tuple]:
    """Split a signature into bands. Each band becomes a bucket key."""
    if len(signature) != bands * rows:
        raise ValueError(f"Expected {bands * rows} values, got {len(signature)}")
    return [(i, tuple(signature[i * rows : (i + 1) * rows])) for i in range(bands)]


def candidate_pairs(signatures: dict[str, list[int]]) -> set[tuple[str, str]]:
    """Return document pairs that match on at least one whole band."""
    buckets = defaultdict(list)
    for doc_id, sig in signatures.items():
        for key in band_keys(sig):
            buckets[key].append(doc_id)
    pairs = set()
    for ids in buckets.values():
        if len(ids) > 1:
            pairs.update(combinations(sorted(ids), 2))
    return pairs


def estimated_similarity(sig_a: list[int], sig_b: list[int]) -> float:
    """Fraction of matching positions, which estimates Jaccard similarity."""
    return sum(x == y for x, y in zip(sig_a, sig_b,strict=True)) / len(sig_a)