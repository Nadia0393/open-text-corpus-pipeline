"""Run the Silver steps in order and write a manifest with per-stage counts."""

import logging
from datetime import date

from pyspark.sql import SparkSession

from open_text_corpus_pipeline.manifest import build_manifest, write_manifest
from open_text_corpus_pipeline.silver.dedup import add_normalized_hash, dedup_exact
from open_text_corpus_pipeline.silver.filters import (
    passes_length,
    passes_non_alnum_ratio,
    passes_repeated_ngrams,
)
from open_text_corpus_pipeline.silver.near_dedup_spark import near_dedup_removals
from open_text_corpus_pipeline.silver.normalize import add_normalized_text

BRONZE = "data/bronze/wikipedia"
SILVER = "data/silver/wikipedia"
MANIFEST_DIR = "data/manifests"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("silver")


def main() -> None:
    spark = SparkSession.builder.master("local[*]").appName("silver").getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    counts: dict[str, int] = {}
    try:
        df = add_normalized_text(spark.read.parquet(BRONZE)).filter("text_normalized IS NOT NULL")
        counts["bronze_in"] = spark.read.parquet(BRONZE).count()
        rows = [r.asDict() for r in df.collect()]

        rows = [r for r in rows if passes_length(r["text_normalized"])]
        counts["after_length"] = len(rows)
        rows = [r for r in rows if passes_non_alnum_ratio(r["text_normalized"])]
        counts["after_symbol_ratio"] = len(rows)
        rows = [r for r in rows if passes_repeated_ngrams(r["text_normalized"])]
        counts["after_trigrams"] = len(rows)

        sdf = add_normalized_hash(spark.createDataFrame(rows))
        deduped = dedup_exact(sdf)
        counts["after_exact_dedup"] = deduped.count()

        removed = near_dedup_removals(spark, deduped)
        counts["near_dup_removed"] = len(removed)
        kept = deduped.filter(~deduped.doc_id.isin(list(removed)))
        counts["final"] = kept.count()

        kept.write.mode("overwrite").parquet(SILVER)
    finally:
        spark.stop()

    manifest = build_manifest("wikipedia-20231101-en", BRONZE, SILVER,
                              rows_in=counts["bronze_in"], rows_out=counts["final"])
    manifest["stage_counts"] = counts
    path = write_manifest(manifest, f"{MANIFEST_DIR}/silver-{date.today().isoformat()}.json")
    log.info("Stage counts: %s, manifest at %s", counts, path)


if __name__ == "__main__":
    main()