"""Spark wrapper for near-dedup: compute signatures, find candidates, verify, and drop."""

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from open_text_corpus_pipeline.silver.near_dedup import (
    VERIFY_THRESHOLD,
    candidate_pairs,
    estimated_similarity,
    minhash_signature,
)


def near_dedup_removals(spark: SparkSession, 
                        df: DataFrame, 
                        text_col: str = "text_normalized",
                        ) -> set[str]:
    """Return doc_ids that should be removed as near-duplicates of a kept document.

    Keeps the lower doc_id of each verified pair, so reruns make the same choice.
    The driver-side candidate step is fine for samples; see DECISIONS.md for scale notes.
    """
    rows = df.filter(F.col(text_col).isNotNull()).select("doc_id", text_col).collect()
    signatures = {r.doc_id: minhash_signature(r[text_col]) for r in rows}

    removed = set()
    for a, b in sorted(candidate_pairs(signatures)):
        if estimated_similarity(signatures[a], signatures[b]) >= VERIFY_THRESHOLD:
            removed.add(b)  # a < b, so the later doc_id is removed
    return removed