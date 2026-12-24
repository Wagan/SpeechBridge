# Third-party review · 0.1.0

This source tree includes project scripts and dependency lists. It does not ship upstream wheels, media tools or model weights. This review covers the main runtime components and is preliminary for any installer. The installed distributions' METADATA and license files were checked alongside upstream sources.

| Component | Evidence and implications |
| --- | --- |
| Python and Tk | Review the [Python license and bundled notices](https://docs.python.org/3/license.html) and Tcl/Tk notices if packaging a runtime. |
| Inference | [faster-whisper](https://github.com/SYSTRAN/faster-whisper/blob/master/LICENSE), [CTranslate2](https://github.com/OpenNMT/CTranslate2/blob/master/LICENSE) and [Silero VAD](https://github.com/snakers4/silero-vad/blob/master/LICENSE) use MIT terms. Preserve required notices when distributing copies. |
| Whisper weights | The installed alias large-v3 resolves to [Systran/faster-whisper-large-v3](https://huggingface.co/Systran/faster-whisper-large-v3), marked MIT. The [OpenAI source model](https://huggingface.co/openai/whisper-large-v3) card lists Apache-2.0. Preserve provenance and review both sets of terms for the exact revision before bundling. |
| Diarization | [pyannote.audio](https://github.com/pyannote/pyannote-audio/blob/develop/LICENSE) and the installed core, database, metrics, pipeline and pyannoteai SDK license files indicate MIT. |
| Weights | [pyannote Community-1](https://huggingface.co/pyannote/speaker-diarization-community-1) lists [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Each user should accept access conditions and authenticate locally. Credit pyannote, link the source and license and identify modifications if sharing the model. Never bundle a personal token. |
| PyTorch stack | [PyTorch](https://github.com/pytorch/pytorch/blob/main/LICENSE) includes BSD-style terms and additional notices. Installed torchaudio uses BSD-2-Clause, torchvision and TorchCodec BSD-3-Clause, torchmetrics Apache-2.0. Inspect each wheel's bundled libraries and notices separately. |
| Media | PyAV metadata lists BSD-3-Clause. [FFmpeg terms](https://ffmpeg.org/legal.html) vary with build options. The tested shared executable reports GPL v3 or later via ffmpeg -L. Check codecs and DLLs separately, including those in wheels. Keep FFmpeg externally supplied for this snapshot. |
| NVIDIA | Installed cuBLAS, NVRTC and cuDNN packages identify proprietary licenses. Check the [CUDA agreement](https://docs.nvidia.com/cuda/eula/index.html) and each package's redistribution terms for the exact version before including any files. |

Before building an installer, inventory the actual binaries, transitive libraries and model revisions, verify redistribution permissions and source obligations, collect notices and obtain a licensing review. A Python package's license alone does not settle the terms for all bundled binaries.

## Original SpeechBridge code

Copyright 2026 Magnetoring LLC (Armenia). Project author — Vagan Sarukhanov.

The author approved the [Apache License 2.0](../LICENSE) for the original SpeechBridge code on 2026-12-24. See the [project notice](../NOTICE). This license does not replace the terms of any third-party software, model or binary described above.

## Corporate identity

The Magnetoring logo is included with permission for SpeechBridge and its screenshots. See [branding](BRANDING.md) for attribution and scope. No fonts are bundled.
