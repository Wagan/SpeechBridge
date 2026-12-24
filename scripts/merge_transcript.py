# -*- coding: utf-8 -*-
"""Сопоставление сегментов Whisper и Pyannote с отчётом о неоднозначных репликах.

Запуск: python scripts/merge_transcript.py YYYY-MM-DD
"""
import re
import sys
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1] / "meetings"
PATTERN = re.compile(r'^\[(\d+:\d+:\d+(?:\.\d+)?)\s*-->\s*(\d+:\d+:\d+(?:\.\d+)?)\]\s*(.*)$')
SPEAKER_PATTERN = re.compile(r'^(SPEAKER_\d+)\b')
MIN_SECONDARY_SECONDS = 0.6
MIN_SECONDARY_RATIO = 0.20


def seconds(value):
    h, m, s = value.split(':')
    return int(h) * 3600 + int(m) * 60 + float(s)


def read_transcript(path):
    result = []
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        match = PATTERN.match(line.strip())
        if match:
            a, b, content = match.groups()
            if content:
                result.append((seconds(a), seconds(b), a, b, content))
    return result


def read_diarization(path):
    result = []
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        match = PATTERN.match(line.strip())
        if match:
            a, b, content = match.groups()
            speaker = SPEAKER_PATTERN.match(content)
            if speaker:
                result.append((seconds(a), seconds(b), speaker.group(1)))
    return sorted(result)


def covered_duration(intervals):
    """Длительность объединения интервалов: не считаем пересечения дважды."""
    if not intervals:
        return 0.0
    intervals = sorted(intervals)
    start, end = intervals[0]
    total = 0.0
    for a, b in intervals[1:]:
        if a <= end:
            end = max(end, b)
        else:
            total += end - start
            start, end = a, b
    return total + end - start


def analyze_speakers(start, end, diarization):
    by_speaker = defaultdict(list)
    for a, b, speaker in diarization:
        if a >= end:
            break
        if b <= start:
            continue
        lo, hi = max(a, start), min(b, end)
        if hi > lo:
            by_speaker[speaker].append((lo, hi))
    durations = {s: covered_duration(v) for s, v in by_speaker.items()}
    if not durations:
        center = (start + end) / 2
        nearest = min(diarization, key=lambda d: max(d[0] - center, center - d[1], 0))[2]
        return nearest, {}, ['Нет пересечения с Pyannote: выбран ближайший голос']
    primary = max(sorted(durations), key=lambda s: durations[s])
    secondary = [(s, d) for s, d in durations.items() if s != primary and
                 d >= MIN_SECONDARY_SECONDS and d >= MIN_SECONDARY_RATIO * max(0.001, end - start)]
    notes = []
    if secondary:
        notes.append('Возможны несколько говорящих: ' + ', '.join(
            f'{s} ({d:.2f} с)' for s, d in sorted(durations.items(), key=lambda x: -x[1])))
    return primary, durations, notes


def main():
    if len(sys.argv) != 2:
        raise SystemExit('Использование: python merge_transcript.py YYYY-MM-DD')
    work = ROOT / sys.argv[1] / 'work'
    transcript_file = work / 'transcript_raw.txt'
    diarization_file = work / 'diarization_raw.txt'
    output_file = work / 'transcript_speakers.txt'
    review_file = work / 'speaker_review.txt'
    for path in (transcript_file, diarization_file):
        if not path.is_file():
            raise SystemExit(f'Не найден входной файл: {path}')
    for path in (output_file, review_file):
        if path.exists():
            raise SystemExit(f'Результат уже существует, перезапись запрещена: {path}')
    transcript = read_transcript(transcript_file)
    diarization = read_diarization(diarization_file)
    print(f'Реплик Whisper: {len(transcript)}')
    print(f'Сегментов диаризации: {len(diarization)}')
    if not transcript or not diarization:
        raise SystemExit('ОШИБКА: входной файл не содержит сегментов.')
    counts = defaultdict(int)
    lines, review = [], []
    for start, end, a, b, content in transcript:
        speaker, durations, notes = analyze_speakers(start, end, diarization)
        counts[speaker] += 1
        lines.append(f'[{a} --> {b}] {speaker}: {content}')
        if notes:
            review.append(f'[{a} --> {b}] {speaker}: {content}\n  ПРОВЕРИТЬ: {"; ".join(notes)}')
    # Сохраняем привычный формат для последующих этапов GUI.
    with output_file.open('x', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    with review_file.open('x', encoding='utf-8') as f:
        f.write('РЕПЛИКИ ДЛЯ ПРОВЕРКИ НА СЛУХ\n'
                'Время относится к двухминутному фрагменту, не к исходной полной записи.\n'
                'Это диагностические предупреждения, а не доказанные смены голоса.\n\n')
        f.write('\n\n'.join(review) + ('\n' if review else 'Неоднозначных реплик не найдено.\n'))
    print(f'Готово. Результат: {output_file}')
    print('Количество реплик по голосам:')
    for speaker in sorted(counts):
        print(f'  {speaker}: {counts[speaker]}')
    print(f'Реплик для проверки: {len(review)}')
    print(f'Отчёт: {review_file}')
    print('ВНИМАНИЕ: реплики с несколькими голосами требуют проверки на слух.')


if __name__ == '__main__':
    main()
