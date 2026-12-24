# Changelog

## 0.1.1 · 2026-12-24 · Multilingual interface and branding

- Added instant Armenian, English and Russian language switching, Windows language detection and a per-user preference. Speech recognition remains Russian.
- Added the Magnetoring header, SpeechBridge application icon, About dialog, progress display and localized log history.
- Made all 50 speaker name fields accessible by scrolling. Preserved worker scripts and transcript formats.
- Added [screenshots and verification results](docs/STAGE_0_1_1_REPORT.md). Interface acceptance and tagging are pending.

- Documented the original [PyTorch installation and RTX 5060 diarization tests](installer/README.md) for installer development in v0.1.2. Current wheel availability remains unverified.

## 0.1.0 · 2026-12-24 · Initial source release

- Released the original SpeechBridge code under the [Apache License 2.0](LICENSE) with [project credits](NOTICE).
- Preserved the Russian Windows workflow for transcription, diarization, speaker review, sample extraction, manual naming and cleanup.
- Made runtime paths relative to the project or configurable through environment variables. Disabled pyannote metrics by default and clarified review timestamps.
- Added separate dependency snapshots, offline tests, three introductory guides and a development roadmap.

Clean installation and end-to-end GPU inference remain unverified.
