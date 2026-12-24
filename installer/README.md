# Windows installer

Target 0.1.2. Offer Armenian, English and Russian setup, validation and recovery messages. Verify Python environments, CUDA, FFmpeg shared DLLs and model access on a clean machine. Review each binary license first. Keep authentication local and preserve meeting data on removal. No installer is shipped here.

## Original diarization environment · 2026-10-06

The project author recorded the following installation sequence on Windows with Python 3.12.10. The second command ran after activation of `diarize-env`.

```powershell
py -3.12 -m venv diarize-env
# After activating diarize-env
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu130
```

The unpinned command installed `torch==2.14.1+cu130`, `torchaudio==2.11.0+cu130` and `torchvision==0.29.1+cu130`. These versions match the [diarization snapshot](../requirements/diarize.txt). Earlier tests of the original application confirmed CUDA operation and speaker diarization on an NVIDIA GeForce RTX 5060.

For v0.1.2, first verify that all three exact Windows CPython 3.12 wheels remain available from the cu130 index. An unpinned installation can resolve to different versions over time. Validate a clean installation and GPU diarization separately on an isolated test system. Leave existing environments intact.
