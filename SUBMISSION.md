# GlyphWeave

**Category** · Intelligent Contracts

GlyphWeave finds the smallest set of pinned Fontsource families that covers a character set, with an option to survive the loss of any single chosen family. It reports all-optimum counts, a representative minimum bundle, the families present in every minimum bundle, and the exact coverage gaps when a bundle is impossible.

The leader and validators independently fetch each release’s CSS range metadata. They project it onto the same code points, compute both coverage plans, and agree on the full matrix and results. The published matrix can be reused to solve smaller character sets without new requests. The independent verifier checks loss tolerance by removing each selected family in turn.

On StudioNet, a mixed-script sample needed two families for ordinary coverage and four to survive losing one. A projection of the same matrix returned two equally small resilient bundles for a narrower character set, with three families in each.

[Source and method](README.md) · [StudioNet contract](https://explorer-studio.genlayer.com/address/0xCc613896426DB178dad8A4347055Aab959a0ab16) · [Finalized publication](https://explorer-studio.genlayer.com/tx/0x3395f278afdc33351b8dbcc5ad63d82b535f7418284436a84e8cfa8268866ef2) · [Proof journal](proofs/studionet.json)
