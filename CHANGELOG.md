# Changelog

## Unreleased

- Documented the original [PyTorch installation and RTX 5060 diarization tests](installer/README.md) for installer development in v0.1.2. Current wheel availability remains unverified.

## 0.1.0 · 2026-12-24 · Initial source release

- Released the original SpeechBridge code under the [Apache License 2.0](LICENSE) with [project credits](NOTICE).
- Preserved the Russian Windows workflow for transcription, diarization, speaker review, sample extraction, manual naming and cleanup.
- Made runtime paths relative to the project or configurable through environment variables. Disabled pyannote metrics by default and clarified review timestamps.
- Added separate dependency snapshots, offline tests, three introductory guides and a development roadmap.

Clean installation and end-to-end GPU inference remain unverified.
