# GlyphWeave

**Category** · Intelligent Contracts

GlyphWeave finds the smallest set of pinned Fontsource families that covers a character set, with an option to survive the loss of any single chosen family. It reports all-optimum counts, a representative minimum bundle, the families present in every minimum bundle, and the exact coverage gaps when a bundle is impossible.

The leader and validators independently fetch each release’s CSS range metadata. They project it onto the same code points, compute both coverage plans, and agree on the full matrix and results. The published matrix can be reused to solve smaller character sets without new requests. The independent verifier checks loss tolerance by removing each selected family in turn.

[Source, method and live demo](README.md)
