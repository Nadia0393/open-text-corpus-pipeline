# Decisions

## Silver quality filter thresholds

These are starting values, not measured cutoffs. I'll check each one against a sample of real documents before trusting it.

- **Length, 200 to 100,000 characters.** Documents under 200 characters are usually stubs or redirects with little usable text. Documents over 100,000 are rare in encyclopedia articles and often lists or tables that behave differently from prose.
- **Non-alphanumeric ratio, at most 0.3.** Prose is mostly letters, digits, and spaces. Menus, code fragments, and garbled text have a high share of symbols. The 0.3 cutoff is a guess that needs a hand review of borderline documents.
- **Repeated trigram fraction, at most 0.2.** A starting guess. Short texts under three words count as having no repeats, so the length filter handles them.

## Exact dedup

- Dedup hashes normalized text, not raw text, so whitespace and encoding variants count as duplicates.
- The kept row is the lowest `doc_id`, so reruns keep the same copy.
- Null text is dropped before dedup, since nulls would collapse into one row.


## Near-dedup parameters

- 128 permutations: the mean estimation error at 64 is about 0.025, and gains beyond 128 are small.
- 16 bands of 8 rows: the candidate threshold is about 0.71, with about 95% recall at 0.8 similarity.
- Verification threshold 0.8 on the MinHash estimate: LSH only proposes candidates, and this decides which are removed.
- Tradeoff noted: 32 bands of 4 rows would catch more pairs at the cost of more candidates to verify. Revisit if recall on a labeled sample is too low.

##Findings

The repeated-phrase filter removes many lists and tables on Wikipedia, so it's too strict for encyclopedia text. It's meant to catch spam, which Wikipedia barely has. Revisit it on web data.