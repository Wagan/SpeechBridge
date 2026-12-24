# Architecture

## Current execution

`start_speech.bat` sets UTF-8 and unbuffered output for the process and launches `scripts/speech_gui.py` in the Whisper environment. Tkinter validates the date and creates a meeting folder. A worker thread launches one subprocess at a time. A queue carries combined stdout and stderr to the Tk thread, polled every 120 ms. The GUI displays the exit status.

| Stage | Runtime and input | Output under meetings/YYYY-MM-DD |
| --- | --- | --- |
| transcribe_full.py | whisper-env, audio/* | work/transcript_raw.txt |
| diarize_full.py | diarize-env, same media and speaker count | work/diarization_raw.txt |
| merge_transcript.py | whisper-env, both raw files | work/transcript_speakers.txt and work/speaker_review.txt |
| extract_speaker_samples.py | whisper-env, diarization and original media via FFmpeg | work/speaker_samples/SPEAKER_XX.wav |
| App.assign_names | Tk, transcript_speakers.txt and manual input | result/transcript_named.txt |
| App.clean | Tk, transcript_named.txt | result/transcript_clean.txt |

The first two steps are independent. Extraction needs diarization only. Merge parses UTF-8 lines like `[00:00:01 --> 00:00:04] Test`. It unions overlapping intervals per label and selects maximum coverage. A secondary voice covering at least 0.6 seconds and 20% of a turn triggers review. Missing overlap falls back to the nearest interval and also triggers review. Sample selection favors low overlap, considers segments of at least six seconds and otherwise uses the longest available segment. Clips are capped at twelve seconds.

## Runtime paths

The parent of scripts is the project root. Default Python locations are whisper-env and diarize-env under that root. Set SPEECHBRIDGE_WHISPER_ENV and SPEECHBRIDGE_DIARIZE_ENV to absolute environment directories to use existing installations. The Whisper process locates cuBLAS and cuDNN under sys.prefix. SPEECHBRIDGE_FFMPEG_BIN points to the shared build directory containing ffmpeg.exe and DLLs. Otherwise the processes rely on PATH. An executable alone may lack the DLLs TorchCodec requires.

The launcher keeps environment changes process-local. The diarization script defaults PYANNOTE_METRICS_ENABLED to false unless already defined. Hub downloads and dependency network behavior remain separate. Use the GUI date workflow for isolation. The legacy transcription CLI can accept an absolute directory.

## Desktop interface · 0.1.1

The App controller in scripts/speech_gui.py inherits the Tk presentation in scripts/presentation.py. The main thread owns widgets and locale changes. The worker thread reads process output and passes it through the existing queue. At most 100 messages are handled per poll. The progress bar shows the latest percentage reported by the running worker. Pyannote may restart progress for each internal phase.

scripts/i18n.py loads three UTF-8 catalogs. Startup reads %LOCALAPPDATA%\SpeechBridge\ui.json, falling back to the Windows user UI language and then English. Without LOCALAPPDATA, the base path is the user home directory. The preference contains only the language code. Settings are never written to a meeting folder or passed to inference.

The last 2,000 application log events are kept in memory as message keys and arguments. Russian worker templates match full console lines, leaving paths and unknown diagnostics untouched. A locale change rerenders this history, progress and UI strings. Closing the window discards the history. See [catalog maintenance](../locales/README.md) and [branding](BRANDING.md).

## Evolution

Keep file contracts stable. Pass recognition language and device to the inference workers only after configuration support lands. Separate display strings from machine-readable labels. A future installer should validate driver, codec and model access independently. A later editor can store corrected segments separately and use original timestamps for playback and export.
