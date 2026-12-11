# open-text-corpus-pipeline

A PySpark pipeline that turns raw public web text into a deduplicated, quality-filtered, versioned dataset, with a manifest for every run. The goal is a reproducible training-data curation workflow in the style of work done for language model pretraining and evaluation.

**Current status:** Bronze layer only. Raw JSONL is ingested, given stable identifiers and content hashes, written as partitioned Parquet, and recorded in a manifest. Normalization, quality filters, deduplication, and the Iceberg output are not yet implemented.

## Data

The pipeline uses the English Wikipedia snapshot `20231101.en` from the Hugging Face dataset `wikimedia/wikipedia`. Wikipedia content is licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). If you redistribute derived data, you must keep that license and give attribution.

Raw and derived data are not stored in this repository. The `data/` directory is git-ignored. To fetch a sample of 10,000 articles:

```bash
uv run python scripts/fetch_wikipedia.py
```

This writes `data/raw/wikipedia_sample.jsonl`.

## Running the Bronze layer

Requirements: Python 3.11, Java 17 (Spark needs a JVM), and [uv](https://docs.astral.sh/uv/).

```bash
uv sync --all-extras --dev
uv run python scripts/fetch_wikipedia.py
uv run python -m open_text_corpus_pipeline.ingest.run_bronze
```

The last command writes:

- `data/bronze/wikipedia/`: Parquet partitioned by `ingest_date`
- `data/manifests/bronze-<date>.json`: the run manifest

Run the tests with:

```bash
uv run ruff check .
uv run pytest -q
```

## Design decisions

**Stable `doc_id`.** Each document ID is built from the source name and the Wikipedia page ID (`wikipedia-20231101-en:<page_id>`). Rerunning on the same input produces the same IDs, so downstream joins and deduplication stay consistent. A random UUID would change on every run.

**Content hash.** `content_hash` is the SHA-256 of the article text. Identical text gives identical hashes, which makes exact-duplicate detection a simple grouping step. Any change to the text changes the hash.

**`ingested_at` is excluded from the hash.** It changes on every run, so including it would make identical content look different each time. Only the metadata changes between runs. The content does not.

**Manifest per run.** Parquet has no transaction log, so each run writes a JSON manifest recording the source, input and output paths, row counts in and out, the package and PySpark versions, the git commit, and a UTC timestamp. The manifest is what makes a run traceable and reproducible. The write step refuses to save a manifest with missing keys.

## Tests

Tests cover:

- content hash determinism, and sensitivity to a one-character change
- `doc_id` stability across runs
- no null or duplicate `doc_id` values in Bronze output
- manifest completeness

Spark starts once per test session through a shared fixture in `tests/conftest.py`.

## Limitations

- **Manifest does not record a dirty working tree.** If code has uncommitted changes when a run happens, the manifest records the last commit, not the code that actually ran.
- **No checksum on the input file.** The manifest records the input path but not its content hash, so it can't detect that the input changed between runs.
- **Only tested on a 10,000-article sample.** Performance and behavior at full scale are unmeasured.
- **Dependency versions are only partly recorded.** The manifest captures the package and PySpark versions, but not the Java version or the full lockfile state.


## Silver layer

The Silver layer cleans the Bronze output and removes low-quality and duplicate documents. Run it after Bronze:

```bash
uv run python -m open_text_corpus_pipeline.silver.run_silver
```

Stages, in order:

1. **Normalize:** Unicode NFC, line endings, and whitespace.
2. **Length filter:** keeps documents between 200 and 100,000 characters.
3. **Symbol-ratio filter:** keeps documents where at most 30% of characters are symbols.
4. **Repeated-trigram filter:** removes documents where more than 20% of word trigrams repeat.
5. **Exact dedup:** keeps one document per normalized-text hash.
6. **Near-dedup:** MinHash (128 permutations) with LSH banding (16 bands of 8 rows), removing documents that match a kept document at 0.8 estimated similarity or higher.

On the 10,000-article Wikipedia sample, the run gave these counts:

| Stage | Documents remaining |
|---|---|
| Bronze input | 10,000 |
| After length | 9,816 |
| After symbol ratio | 9,816 |
| After trigrams | 9,540 |
| After exact dedup | 9,540 |
| Final, after near-dedup | 9,517 |

The run writes `data/silver/wikipedia/` and a manifest in `data/manifests/` with these counts.

**Known issue:** the repeated-trigram filter removes many lists, tables, and season pages on Wikipedia. Its threshold was not tuned for encyclopedia text, and its real test is web data. See `DECISIONS.md`.

## Future work

- Iceberg output with snapshot-based time travel
- Distributed near-dedup. The current candidate step runs on the driver, which won't scale to a full corpus.
- Quality gates that fail the run when a stage removes too many documents
- Evaluating filter precision on a hand-labeled sample
- Running on Common Crawl data, where the symbol-ratio and trigram filters have more to catch
- Stripping wiki table and list markup before the trigram filter runs
## License

Code is licensed under the MIT License. See [LICENSE](LICENSE). The Wikipedia data is licensed separately under CC BY-SA 4.0, as noted above.