# Garuḍa Purāṇa

> **Thesis:** Traces how Viṣṇu's teaching to Garuḍa weaves cosmology, dharma, āyurveda, yoga, and the soul's post-mortem journey across the canon's shared deities and concepts.

Tradition Pack `garudap` (`packs/garuda-purana/`) of Viśvarūpa.

## Scope & Structure

- **Kāṇḍa 1 (`Ācāra-kāṇḍa` / Pūrva-khaṇḍa):** 240 chapters covering cosmology, Vaiṣṇava worship, temple architecture, gemology, dharma, *nīti*, *Dhanvantari Saṃhitā* (āyurveda), and *Brahma Gītā* (yoga).
- **Kāṇḍa 2 (`Preta-kāṇḍa` / Dharma-kāṇḍa):** 49 chapters on death, *śrāddha* rites, and the soul's journey.
- **Kāṇḍa 3 (`Brahma-kāṇḍa` / Mokṣa-kāṇḍa):** 29 chapters on Vedāntic theology, *bhakti*, and liberation.
- **Corpus totals:** 317 parsed adhyāyas, 12,033 verses, 289 hub-linked entities, and 9,430 cited edges.

## Sources

- **Sanskrit primary text:** [Garuḍapurāṇam on Sanskrit Wikisource](https://sa.wikisource.org/wiki/%E0%A4%97%E0%A4%B0%E0%A5%81%E0%A4%A1%E0%A4%AA%E0%A5%81%E0%A4%B0%E0%A4%BE%E0%A4%A3%E0%A4%AE%E0%A5%8D) (`CC BY-SA 4.0`). Exact page IDs, revision IDs, and SHA-256 hashes are pinned in `source-revisions.json`.

## Known Gaps & Next Steps

- **English gloss:** Not yet aligned; public-domain Indian translation (e.g. M. N. Dutt, 1908) or in-agent study renderings (`visvarupa gloss build garuda-purana`) can be added in a follow-up.
- **Deep causal extraction:** Entity mentions and speaker turns are deterministically tagged; chapter-level causal/doctrinal extraction can be run via `visvarupa queue build garuda-purana`.
