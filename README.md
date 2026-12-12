# GlyphWeave

**Find the smallest font bundle that survives the loss of a family.**

[![GenVM checks](https://github.com/mohammadisina1988-jpg/glyph-weave/actions/workflows/checks.yml/badge.svg)](https://github.com/mohammadisina1988-jpg/glyph-weave/actions/workflows/checks.yml)

[Contract](contracts/glyph_weave.py) · [Tests](tests/direct) · [Submission](SUBMISSION.md)

[StudioNet contract](https://explorer-studio.genlayer.com/address/0xCc613896426DB178dad8A4347055Aab959a0ab16) · [Finalized proof](proofs/studionet.json) · [Hosted verification](https://github.com/mohammadisina1988-jpg/glyph-weave/actions/runs/49016501206)

GlyphWeave builds an onchain coverage matrix from pinned Fontsource releases. A localization team can check a shared character set once, then compare deployable fallback bundles for individual pages or locales using contract reads.

```mermaid
flowchart LR
    P[Corpus and pinned families] --> L[Leader fetches unicode-range metadata]
    P --> V[Validators independently fetch metadata]
    L --> G{Exact coverage and both optima agree}
    V --> G
    G --> M[Immutable coverage matrix]
    M --> S[Project any subset with one or two providers]
```

## Coverage and consensus

`publish(text, packages)` accepts up to 96 distinct Unicode scalar values and up to eight exact `family@x.y.z` releases. The same family can appear only once. Each node reads the pinned packages’ `unicode.json` directly from jsDelivr and intersects each family’s declared CSS `unicode-range` with the requested code points. Whitespace inside the corpus is significant except for tab, carriage return and line feed. Unicode normalization is left to the caller so the matrix represents the actual code points requested. [Fontsource subsets](https://fontsource.org/docs/getting-started/subsets) · [CSS range semantics](https://www.w3.org/TR/css-fonts-4/#descdef-font-face-unicode-range)

Validators must agree on every bit in the coverage matrix and both plans. A metadata difference outside the requested code points has no effect. A discrepancy inside the matrix causes a disagreement even when it leaves the optimum unchanged. Missing or invalid metadata leaves the snapshot unpublished. [GenLayer equivalence](https://docs.genlayer.com/developers/intelligent-contracts/equivalence-principle)

For each possible bundle, the solver accumulates two bitsets. The first marks code points covered at least once. The second marks code points covered by two distinct families. The second is exactly the set still covered after any one family is removed. Exhaustive enumeration of at most 255 bundles yields the minimum size, the number of equally small solutions, the lexicographically first solution, and the families present in every optimum. An impossible plan reports every under-covered code point.

| Method | Result |
| --- | --- |
| `publish(text, packages)` | Store or return the immutable snapshot for the canonical request. |
| `get(id)` | Read the points, families, coverage and original plans. Bit `i` of each hex mask corresponds to `points[i]`. |
| `project(id, text, copies)` | Reuse the matrix for a subset of its code points. Choose `1` for ordinary coverage or `2` for single-family loss tolerance. |

The snapshot ID is SHA-256 over compact JSON containing the sorted exact package identifiers and sorted code points. Reordered text, repeated characters and reordered families reuse the same snapshot. The result describes declared coverage. Actual glyph rendering depends on the font files, the chosen face and the shaping engine. Single-family loss assumes one family at a time, so a shared CDN outage falls outside the model.

## StudioNet demonstration

The demo checks pinned versions of Amiri, Noto Sans, Noto Sans Arabic, Noto Sans Devanagari and Roboto for `A Ω س अ`. It then projects the same snapshot onto `A Ω س` and checks both bundle sizes. The independent JavaScript verifier explicitly removes each family from each trial bundle to check loss tolerance.

| Corpus | Ordinary minimum | Loss-tolerant minimum | Loss-tolerant optima |
| --- | ---: | ---: | ---: |
| `A Ω س अ` | 2 | 4 | 1 |
| `A Ω س` | 1 | 3 | 2 |

Amiri and Noto Sans Arabic are required in both minimum loss-tolerant bundles for the smaller corpus. Noto Sans and Roboto can substitute for each other in that third slot.

| Finalized transaction | Agree votes |
| --- | ---: |
| [Deploy](https://explorer-studio.genlayer.com/tx/0x36fbdac8cf908b3d6afce406836a947afb6bfc0326338513f26c6adfe538a65a) | 3/5 |
| [Publish coverage matrix](https://explorer-studio.genlayer.com/tx/0x3395f278afdc33351b8dbcc5ad63d82b535f7418284436a84e8cfa8268866ef2) | 3/5 |

## Reproduce

```sh
python -m pip install -r requirements-dev.txt
genvm-lint download --version v0.2.16
genvm-lint check contracts/glyph_weave.py
python -m pytest tests/direct -q
npm ci
npm run preflight
npm run verify
```

`npm run verify` uses read-only requests to check the exact deployed source, transaction results, votes, stored matrix and both live projections against the independent solver. [GenVM lint and seven tests](https://github.com/mohammadisina1988-jpg/glyph-weave/actions/runs/49014743160)
