# SpeechBridge requirements · v0.1.1

SpeechBridge processes a recording on a Windows workstation. The operator verifies speaker labels and supplies names. A speaker label is local to one recording. The application does not maintain a biometric identity database.

| Action | Expected behavior |
| --- | --- |
| Prepare | Validate a calendar date in YYYY-MM-DD format. Create audio, work and result directories. Copy one supported input, preserving the original. |
| Transcribe | Write Russian text with start and end times using faster-whisper large-v3. |
| Diarize | Accept 1–50 speakers in the GUI. Write time intervals and anonymous labels using Community-1. |
| Merge | Select a speaker for each text segment and flag uncertain assignments for listening. |
| Extract | Produce a short mono 16 kHz PCM WAV for each label with a usable segment. |
| Identify | Allow manual names. Preserve labels for blank fields. |
| Clean | Join adjacent turns by the same speaker when the gap is 0–2 seconds inclusive. Preserve the outer timestamps. |

The GUI provides progress, subprocess logs, error dialogs and a folder shortcut. Operators can run stages separately when their inputs exist. Existing stage outputs should be preserved. Incomplete runs and simultaneous edits require manual review.

## Boundaries

- One recording per date. Use WAV, FLAC, MP3, M4A or MP4 across all stages. Codec support depends on the local decoders.
- Timecodes refer to the supplied media. Speech recognition, overlap and speaker attribution require human review.
- Keep audio, clips, paths, identities, text and credentials private. Model retrieval may require network access and authentication.
- Offer Հայերեն, English and Русский in the header without restart. Use a valid per-user preference first, then the supported Windows display language, then English.
- Refresh controls, status, progress and application log messages on selection. Preserve input values, active work, Russian recognition, saved text, filenames and identifiers. Native Windows controls and library diagnostics may follow their own language.
- Provide localized name entry with scrolling, an About dialog with developer, author, contact, license and website links, and a visible indicator of the fixed recognition language.
- Installer localization is planned for 0.1.2. Keep the three user guides aligned.
- A release must document the tested environment and distinguish simulated tests from actual inference.
