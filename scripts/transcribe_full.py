import os
import sys
import time
from pathlib import Path

# ============================================================
# ОБЩИЕ ПУТИ
# ============================================================

SPEECH_ROOT = Path(__file__).resolve().parents[1]
MEETINGS_ROOT = SPEECH_ROOT / "meetings"

# CUDA DLL
os.add_dll_directory(
    str(Path(sys.prefix) / "Lib" / "site-packages" / "nvidia" / "cublas" / "bin")
)
os.add_dll_directory(
    str(Path(sys.prefix) / "Lib" / "site-packages" / "nvidia" / "cudnn" / "bin")
)

cuda_dirs = [
    str(Path(sys.prefix) / "Lib" / "site-packages" / "nvidia" / "cublas" / "bin"),
    str(Path(sys.prefix) / "Lib" / "site-packages" / "nvidia" / "cudnn" / "bin"),
]

_cuda_dll_handles = [os.add_dll_directory(p) for p in cuda_dirs]
os.environ["PATH"] = os.pathsep.join(cuda_dirs + [os.environ.get("PATH", "")])

from faster_whisper import WhisperModel


def format_time(seconds):
    seconds = max(0, int(seconds))
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    return f"{h:02d}:{m:02d}:{s:02d}"


def find_audio(audio_dir):
    extensions = {
        ".m4a", ".mp3", ".wav", ".flac",
        ".aac", ".ogg", ".opus", ".mp4"
    }

    files = sorted(
        p for p in audio_dir.iterdir()
        if p.is_file() and p.suffix.lower() in extensions
    )

    if not files:
        raise FileNotFoundError(
            f"В папке не найден аудиофайл:\n{audio_dir}"
        )

    if len(files) > 1:
        print("В папке audio найдено несколько аудиофайлов:")
        for p in files:
            print(f"  - {p.name}")
        raise RuntimeError(
            "Оставьте в папке audio один исходный аудиофайл."
        )

    return files[0]


# ============================================================
# ВЫБОР ПАПКИ СОВЕЩАНИЯ
# ============================================================

if len(sys.argv) < 2:
    print("Не указана папка совещания.")
    print()
    print("Пример:")
    print(r"python scripts/transcribe_full.py 2000-01-01")
    sys.exit(1)

meeting_arg = sys.argv[1]
candidate = Path(meeting_arg)

if candidate.is_absolute():
    meeting_dir = candidate
else:
    meeting_dir = MEETINGS_ROOT / meeting_arg

audio_dir = meeting_dir / "audio"
work_dir = meeting_dir / "work"
result_dir = meeting_dir / "result"

if not meeting_dir.exists():
    raise FileNotFoundError(
        f"Папка совещания не найдена:\n{meeting_dir}"
    )

if not audio_dir.exists():
    raise FileNotFoundError(
        f"Папка audio не найдена:\n{audio_dir}"
    )

work_dir.mkdir(parents=True, exist_ok=True)
result_dir.mkdir(parents=True, exist_ok=True)

audio_file = find_audio(audio_dir)
output_file = work_dir / "transcript_raw.txt"


# ============================================================
# WHISPER
# ============================================================

print()
print("=" * 70)
print(f"Совещание: {meeting_dir.name}")
print(f"Аудио:     {audio_file}")
print(f"Результат: {output_file}")
print("=" * 70)
print()

if output_file.exists():
    print(f"ОШИБКА: выходной файл уже существует: {output_file}")
    print("Распознавание отменено. Существующий результат сохранён.")
    raise SystemExit(1)

print("Загрузка Whisper large-v3...")

model = WhisperModel(
    "large-v3",
    device="cuda",
    compute_type="float16"
)

print("Модель загружена.")
print("Начинаю распознавание полной записи...")
print()

start_time = time.time()

segments, info = model.transcribe(
    str(audio_file),
    language="ru",

    beam_size=8,
    best_of=8,
    temperature=0.0,

    vad_filter=True,
    vad_parameters=dict(
        min_silence_duration_ms=500
    ),

    condition_on_previous_text=False,
)

# faster-whisper определяет продолжительность записи автоматически
total_seconds = float(info.duration)

print(f"Продолжительность записи: {format_time(total_seconds)}")
print()

with open(output_file, "w", encoding="utf-8") as f:

    f.write("РАСШИФРОВКА АУДИОЗАПИСИ\n")
    f.write("=" * 70 + "\n")
    f.write(f"Совещание: {meeting_dir.name}\n")
    f.write(f"Файл: {audio_file.name}\n")
    f.write("Модель: faster-whisper large-v3\n")
    f.write("Язык: русский\n")
    f.write(f"Продолжительность: {format_time(total_seconds)}\n")
    f.write("=" * 70 + "\n\n")
    f.flush()

    for segment in segments:

        current = segment.end

        if total_seconds > 0:
            percent = min(100.0, current / total_seconds * 100)
        else:
            percent = 0.0

        elapsed = time.time() - start_time

        if current > 0 and total_seconds > 0:
            estimated_total = elapsed / current * total_seconds
            remaining = max(0, estimated_total - elapsed)
        else:
            remaining = 0

        line = (
            f"[{format_time(segment.start)} --> "
            f"{format_time(segment.end)}] "
            f"{segment.text.strip()}"
        )

        f.write(line + "\n")
        f.flush()

        bar_length = 40
        filled = int(bar_length * percent / 100)
        bar = "█" * filled + "░" * (bar_length - filled)

        status = (
            f"\r[{bar}] "
            f"{percent:5.1f}%  "
            f"{format_time(current)} / "
            f"{format_time(total_seconds)}  "
            f"осталось ~{format_time(remaining)}"
        )

        sys.stdout.write(status)
        sys.stdout.flush()


elapsed = time.time() - start_time

print()
print()
print("Распознавание завершено.")
print(f"Время обработки: {format_time(elapsed)}")
print("Результат сохранён:")
print(output_file)
