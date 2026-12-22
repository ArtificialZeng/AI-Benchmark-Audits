# When two choices have the same text

[简体中文](README.zh-CN.md) · [Language table](collisions.csv) · [Flagged row numbers](flags.csv) · [Source manifest](manifest.csv)

**244 of 196,588 language–question rows** in [OpenAI’s MMMLU release](https://huggingface.co/datasets/openai/MMMLU/tree/325a01dc3e173cac1578df94120499aaca2e2504/test) have a labeled choice whose text is exactly the same as another choice in the same row. The unit is one row in one language. Equivalent questions in different languages count separately.

## What does this change?

The 14 files have 14,042 rows each. In 479 rows at least two choices match. In 244 of those rows the labeled choice belongs to a matching pair or larger set. Converting to Unicode NFC and collapsing whitespace raises the totals to 490 and 250. Five rows have at least one blank choice. Text comparisons preserve case and punctuation.

In a hypothetical single-letter evaluation, giving credit to any choice with the exact same text as the labeled one could raise a pooled, equally row-weighted score by **at most 0.125 percentage points** (244 / 196,588 × 100, rounded up). It could also change nothing. No model predictions were examined. A visible duplicate does not establish that multiple positions are semantically interchangeable or that translation introduced an error. No recommendation to change official scoring follows.

## Why comparing whole files by row can mislead

French, Arabic and Brazilian Portuguese share an identical answer-letter sequence. At the same row positions, Chinese differs from French 176 times, Korean 116 times. All these differences fall inside one 237-row world history section. A displacement of three rows yields 176 matches over 234 overlapping positions for Chinese, compared with 61 of 237 without displacement.

As a separate check, take the sorted sequence of three- and four-digit runs in each question after NFKC normalization. Keep only nonempty signatures unique in each member of a language pair. For Chinese–French, all 14 links point to other positions. For Korean–French, 5 of 11 do. All 25 links agree on the letter after matching. These small, selected sets support an ordering explanation for some rows. A digit signature does not prove semantic equivalence. There is no basis for counting the 292 position differences as incorrect answers.

## Verify

Run `python3 reproduce.py` offline in this directory to reconstruct the aggregate table from the released row flags and manifest. The flags omit all question and answer text, as well as the labeled position. Row numbers are one-based after the header. `different` counts distinct choice strings and `gold_count` counts occurrences of the labeled string among the four options.

For an independent extraction, run `python3 reproduce.py --extract` with curl and network access. It downloads the 14 pinned source files, checks SHA-256, and verifies flags and totals. Run `python3 order.py` afterward to reconstruct the alignment check in [order.csv](order.csv). The inputs are public [MMMLU](https://huggingface.co/datasets/openai/MMMLU) data retrieved on 21 December 2026 UTC, revision `325a01dc3e173cac1578df94120499aaca2e2504`. This independent audit does not redistribute the original test files.
