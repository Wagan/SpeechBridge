import os
import sys
import time
from pathlib import Path

# TorchCodec needs the FFmpeg shared build on PATH before loading pyannote.
os.environ.setdefault("PYANNOTE_METRICS_ENABLED", "false")
FFMPEG_BIN = os.environ.get("SPEECHBRIDGE_FFMPEG_BIN")
if FFMPEG_BIN:
    os.environ["PATH"] = FFMPEG_BIN + os.pathsep + os.environ.get("PATH", "")

import torch
from pyannote.audio import Pipeline

MEETINGS_ROOT = Path(__file__).resolve().parents[1] / "meetings"
AUDIO_EXTENSIONS = {".m4a", ".mp3", ".wav", ".flac", ".mp4", ".ogg"}


def fmt_time(seconds):
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = seconds % 60
    return f"{h:02d}:{m:02d}:{s:05.2f}"


def main():
    if len(sys.argv) != 3:
        print("Использование: python diarize_full.py YYYY-MM-DD NUM_SPEAKERS")
        print("Пример: python diarize_full.py 2000-01-01 2")
        raise SystemExit(2)

    meeting_name = sys.argv[1]
    try:
        num_speakers = int(sys.argv[2])
        if num_speakers < 1:
            raise ValueError
    except ValueError:
        print("ОШИБКА: NUM_SPEAKERS должно быть положительным целым числом.")
        raise SystemExit(2)

    meeting_dir = MEETINGS_ROOT / meeting_name
    audio_dir = meeting_dir / "audio"
    work_dir = meeting_dir / "work"
    if not audio_dir.is_dir():
        print(f"ОШИБКА: папка аудио не найдена: {audio_dir}")
        raise SystemExit(1)

    audio_files = sorted(
        p for p in audio_dir.iterdir()
        if p.is_file() and p.suffix.lower() in AUDIO_EXTENSIONS
    )
    if len(audio_files) != 1:
        print(f"ОШИБКА: ожидался один аудиофайл, найдено: {len(audio_files)}")
        for p in audio_files:
            print(f"  {p.name}")
        raise SystemExit(1)

    audio_file = audio_files[0]
    output_file = work_dir / "diarization_raw.txt"
    if output_file.exists():
        print(f"ОШИБКА: выходной файл уже существует: {output_file}")
        print("Диаризация отменена. Существующий результат сохранён.")
        raise SystemExit(1)

    print(f"Совещание: {meeting_name}")
    print(f"Аудио: {audio_file}")
    print(f"Результат: {output_file}")
    print(f"Количество участников: {num_speakers}")
    print("Загружаю модель диаризации...")
    pipeline = Pipeline.from_pretrained("pyannote/speaker-diarization-community-1")
    print("Переношу модель на GPU...")
    pipeline.to(torch.device("cuda"))

    last_percent = -1

    def progress_hook(step_name, step_artifact, file=None, total=None, completed=None):
        nonlocal last_percent
        if total is None or completed is None or total == 0:
            return
        percent = min(100, int(100 * completed / total))
        if percent != last_percent:
            bar_width = 40
            filled = int(bar_width * percent / 100)
            bar = "█" * filled + "░" * (bar_width - filled)
            print(f"\r[{bar}] {percent:3d}%  {step_name}", end="", flush=True)
            last_percent = percent

    print("Начинаю полную диаризацию...")
    start_time = time.time()
    output = pipeline(str(audio_file), num_speakers=num_speakers, hook=progress_hook)
    print("\nДиаризация завершена. Сохраняю результат...")

    work_dir.mkdir(parents=True, exist_ok=True)
    # Exclusive creation prevents overwriting a file created during processing.
    with output_file.open("x", encoding="utf-8") as f:
        for turn, speaker in output.speaker_diarization:
            f.write(f"[{fmt_time(turn.start)} --> {fmt_time(turn.end)}] {speaker}\n")

    elapsed = time.time() - start_time
    print(f"Готово. Время обработки: {fmt_time(elapsed)}")
    print(f"Результат сохранён: {output_file}")


if __name__ == "__main__":
    main()
