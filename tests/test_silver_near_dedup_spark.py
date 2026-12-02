from open_text_corpus_pipeline.silver.near_dedup_spark import near_dedup_removals

BASE = " ".join(f"word{i}" for i in range(200))
NEAR = " ".join(f"word{i}" for i in range(199)) + " changed"
UNRELATED = " ".join(f"other{i}" for i in range(200))


def test_near_duplicate_is_removed_and_later_id_dropped(spark):
    df = spark.createDataFrame(
        [("a", BASE), ("b", NEAR)], ["doc_id", "text_normalized"]
    )
    assert near_dedup_removals(spark, df) == {"b"}


def test_unrelated_documents_are_kept(spark):
    df = spark.createDataFrame(
        [("a", BASE), ("c", UNRELATED)], ["doc_id", "text_normalized"]
    )
    assert near_dedup_removals(spark, df) == set()


def test_null_text_is_ignored(spark):
    df = spark.createDataFrame(
        [("a", BASE), ("b", None)], ["doc_id", "text_normalized"]
    )
    assert near_dedup_removals(spark, df) == set()