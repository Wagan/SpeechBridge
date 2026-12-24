import os
import shutil
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FFMPEG = (Path(os.environ["SPEECHBRIDGE_FFMPEG_BIN"]) / "ffmpeg.exe"
          if os.environ.get("SPEECHBRIDGE_FFMPEG_BIN") else shutil.which("ffmpeg.exe"))
TARGET_DURATION = 12.0
MIN_DURATION = 6.0
PATTERN = re.compile(r"^\[(\d+:\d+:\d+(?:\.\d+)?)\s*-->\s*(\d+:\d+:\d+(?:\.\d+)?)\]\s+(SPEAKER_\d+)")


def time_to_seconds(value):
    h, m, s = value.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def ff_time(value):
    h = int(value // 3600)
    m = int((value % 3600) // 60)
    return f"{h:02d}:{m:02d}:{value % 60:06.3f}"


def main():
    if len(sys.argv) != 2 or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", sys.argv[1]):
        raise SystemExit("Использование: python extract_speaker_samples.py ГГГГ-ММ-ДД")
    meeting = ROOT / "meetings" / sys.argv[1]
    audio_dir = meeting / "audio"
    diarization_file = meeting / "work" / "diarization_raw.txt"
    output_dir = meeting / "work" / "speaker_samples"

    if not audio_dir.is_dir():
        raise SystemExit(f"Нет папки с аудио: {audio_dir}")
    audio_files = sorted(p for p in audio_dir.iterdir() if p.is_file() and p.suffix.lower() in {".m4a", ".wav", ".mp3", ".flac", ".mp4"})
    if len(audio_files) != 1:
        raise SystemExit(f"Ожидается ровно один аудиофайл в {audio_dir}; найдено: {len(audio_files)}")
    if not diarization_file.is_file():
        raise SystemExit(f"Нет файла диаризации: {diarization_file}")
    if not FFMPEG or not Path(FFMPEG).is_file():
        raise SystemExit(f"Не найден FFmpeg: {FFMPEG}")

    segments = []
    with diarization_file.open("r", encoding="utf-8-sig") as f:
        for line in f:
            match = PATTERN.match(line.strip())
            if match:
                start, end, speaker = match.groups()
                start, end = time_to_seconds(start), time_to_seconds(end)
                if end > start:
                    segments.append({"start": start, "end": end, "speaker": speaker})
    if not segments:
        raise SystemExit("В файле диаризации нет корректных сегментов")

    speakers = defaultdict(list)
    for segment in segments:
        speakers[segment["speaker"]].append(segment)

    # Защита от частичного обновления: если хотя бы один образец существует,
    # ничего не создаём и не перезаписываем.
    existing = [output_dir / f"{speaker}.wav" for speaker in sorted(speakers) if (output_dir / f"{speaker}.wav").exists()]
    if existing:
        raise SystemExit("ОТМЕНА: уже существуют образцы, перезапись запрещена:\n" + "\n".join(map(str, existing)))

    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"Аудио: {audio_files[0]}")
    print(f"Голосов: {len(speakers)}")
    print(f"Образцы: {output_dir}")

    for speaker in sorted(speakers):
        candidates = []
        for item in speakers[speaker]:
            duration = item["end"] - item["start"]
            if duration < MIN_DURATION:
                continue
            overlap = sum(max(0.0, min(item["end"], other["end"]) - max(item["start"], other["start"]))
                          for other in segments if other["speaker"] != speaker)
            candidates.append((overlap, -duration, item))
        if candidates:
            candidates.sort(key=lambda x: (x[0], x[1]))
            candidate = candidates[0][2]
        else:
            candidate = max(speakers[speaker], key=lambda x: x["end"] - x["start"])
        duration = min(TARGET_DURATION, candidate["end"] - candidate["start"])
        output_file = output_dir / f"{speaker}.wav"
        print(f"{speaker}: {ff_time(candidate['start'])} --> {ff_time(candidate['start'] + duration)} ({duration:.1f} сек.)")
        subprocess.run([str(FFMPEG), "-n", "-loglevel", "error", "-ss", ff_time(candidate["start"]),
                        "-i", str(audio_files[0]), "-t", f"{duration:.3f}", "-ac", "1", "-ar", "16000",
                        "-c:a", "pcm_s16le", str(output_file)], check=True)
    print("Готово. Файлы сохранены в:", output_dir)


if __name__ == "__main__":
    main()
