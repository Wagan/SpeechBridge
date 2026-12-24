# SpeechBridge

[Հայերեն](README.hy.md) · [English](README.md) · [Русский](README.ru.md)

SpeechBridge is a Windows desktop application for transcribing recorded meetings locally. Whisper turns speech into timestamped text. Pyannote assigns speaker labels. Listen to short clips and enter names yourself. Check uncertain turns against the recording before sharing a transcript.

**v0.1.1 adds Armenian, English and Russian controls.** Use the language switch in the top bar at any time. On first launch the app follows the Windows display language if supported, otherwise English. It saves your choice in `%LOCALAPPDATA%\SpeechBridge\ui.json`. Recognition stays in Russian. Switching the interface preserves speaker labels, file names and transcript text. There is no installer yet.

![SpeechBridge main window in English](docs/screenshots/speechbridge-en.png)

## Run from source

Use 64-bit Python 3.12 with Tk, an NVIDIA GPU with a compatible driver and a shared FFmpeg build including DLLs. Create separate environments in the repository root. The dependency files capture the original machine. A clean installation has not been verified. In PowerShell, adjust the example FFmpeg path.

**Installation caveat.** The [CUDA 13.0 index](https://download.pytorch.org/whl/cu130/torch/) checked for this snapshot did not list torch 2.14.1+cu130 for Windows CPython 3.12. The commands below need matching wheels. If both environments are already available, set SPEECHBRIDGE_WHISPER_ENV and SPEECHBRIDGE_DIARIZE_ENV to their absolute directories and skip creation and installation. Use the existing diarization environment for [Hub login](https://huggingface.co/docs/huggingface_hub/guides/cli).

```powershell
py -3.12 -m venv whisper-env
py -3.12 -m venv diarize-env
.\whisper-env\Scripts\python.exe -m pip install -r requirements/whisper.txt
.\diarize-env\Scripts\python.exe -m pip install -r requirements/diarize.txt --extra-index-url https://download.pytorch.org/whl/cu130
$env:SPEECHBRIDGE_FFMPEG_BIN = 'C:\ffmpeg\shared\bin'
.\diarize-env\Scripts\hf.exe auth login
.\start_speech.bat
```

Accept the [Community-1 access terms](https://huggingface.co/pyannote/speaker-diarization-community-1) before running the login command. Enter a read token only at the prompt. Initial model downloads require network access. Local processing does not guarantee offline operation.

1. Choose a unique date, speaker count and one recording. Use WAV, FLAC, MP3, M4A or MP4. Prepare the meeting folder.
2. Run steps 1–4 in order. Review `work/speaker_review.txt` and listen to WAV clips in `work/speaker_samples`.
3. Assign names in step 5 and combine consecutive turns in step 6. Open `meetings/YYYY-MM-DD/result/transcript_clean.txt`.

Keep the entire meeting folder private. It contains a copy of the input. Existing outputs can block retries. Back them up before troubleshooting.

The original SpeechBridge code is licensed under the [Apache License 2.0](LICENSE). Third-party software and models retain their own terms. A clean installation and full GPU inference have not been verified.

[Third-party terms](docs/THIRD_PARTY.md) · [Roadmap](docs/ROADMAP.md)

Copyright 2026 Magnetoring LLC (Armenia).

Project author — Vagan Sarukhanov · [vagan@magnetoring.am](mailto:vagan@magnetoring.am) · [GitHub](https://github.com/Wagan/SpeechBridge)
