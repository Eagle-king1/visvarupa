# Devī Bhāgavata Purāṇa

> **Thesis:** Traces how the Devī Bhāgavata Purāṇa elevates Mahādevī as the supreme cosmic principle (*Śakti* / *Māyā*), linking all 12 skandhas to the canon's shared deities, sages, and philosophical hubs.

Tradition Pack `devibh` (`packs/devi-bhagavata-purana/`) of Viśvarūpa.

## Scope & Structure

- **12 Skandhas, 318 Adhyāyas:** Complete Sanskrit text across all twelve skandhas (`skandha.adhyaya.shloka`).
- **Corpus totals:** 18,361 verses, 294 hub-linked entities, 13,939 cited edges, and 1,359 speaker turns (574 resolved).

## Sources

- **Sanskrit primary text:** [Devībhāgavatapurāṇam on Sanskrit Wikisource](https://sa.wikisource.org/wiki/%E0%A4%A6%E0%A5%87%E0%A4%B5%E0%A5%80%E0%A4%AD%E0%A4%BE%E0%A4%97%E0%A4%B5%E0%A4%A4%E0%A4%AA%E0%A5%81%E0%A4%B0%E0%A4%BE%E0%A4%A3%E0%A4%AE%E0%A5%8D) (`CC BY-SA 4.0`). Exact page IDs, revision IDs, and SHA-256 hashes are pinned in `source-revisions.json`.

## Known Gaps & Next Steps

- **English gloss:** Public-domain Indian translation (e.g. Swami Vijñānānanda) or in-agent study renderings (`visvarupa gloss build devi-bhagavata-purana`) can be aligned in a follow-up.
- **Deep causal extraction:** Entity mentions and speaker turns are deterministically tagged; chapter-level extraction can be run via `visvarupa queue build devi-bhagavata-purana`.
