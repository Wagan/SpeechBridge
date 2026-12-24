# -*- coding: utf-8 -*-
"""Графическая оболочка существующего конвейера SpeechBridge. Python 3.12, Tkinter."""
import os
import re
import sys
import shutil
import queue
import threading
import subprocess
import datetime
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog

ROOT = Path(__file__).resolve().parents[1]
MEETINGS = ROOT / 'meetings'
SCRIPTS = ROOT / 'scripts'
WHISPER_PYTHON = Path(os.environ.get("SPEECHBRIDGE_WHISPER_ENV", ROOT / "whisper-env")) / 'Scripts' / 'python.exe'
DIARIZE_PYTHON = Path(os.environ.get("SPEECHBRIDGE_DIARIZE_ENV", ROOT / "diarize-env")) / 'Scripts' / 'python.exe'
AUDIO_EXT = {'.m4a', '.wav', '.mp3', '.flac', '.aac', '.ogg', '.opus', '.mp4'}
STAGES = [
    ('1. Распознать речь (Whisper)', 'transcribe_full.py', 'transcript_raw.txt'),
    ('2. Разделить голоса (pyannote)', 'diarize_full.py', 'diarization_raw.txt'),
    ('3. Объединить текст и голоса', 'merge_transcript.py', 'transcript_speakers.txt'),
    ('4. Создать образцы голосов', 'extract_speaker_samples.py', None),
]

class App:
    def __init__(self, root):
        self.root = root
        root.title('Расшифровка совещаний — Whisper + pyannote')
        root.geometry('890x690')
        root.minsize(740, 560)
        self.q = queue.Queue()
        self.busy = False
        self.meeting = tk.StringVar(value=datetime.date.today().isoformat())
        self.audio = tk.StringVar()
        self.speakers = tk.StringVar(value='9')
        self.status = tk.StringVar(value='Готово к работе')
        outer = ttk.Frame(root, padding=12)
        outer.pack(fill='both', expand=True)
        row = ttk.Frame(outer)
        row.pack(fill='x', pady=4)
        ttk.Label(row, text='Дата совещания:').pack(side='left')
        ttk.Entry(row, textvariable=self.meeting, width=14).pack(side='left', padx=(6, 18))
        ttk.Label(row, text='Количество говорящих:').pack(side='left')
        ttk.Spinbox(row, from_=1, to=50, textvariable=self.speakers, width=6).pack(side='left', padx=6)
        row = ttk.Frame(outer)
        row.pack(fill='x', pady=5)
        ttk.Label(row, text='Исходный аудиофайл:').pack(anchor='w')
        sub = ttk.Frame(row)
        sub.pack(fill='x')
        ttk.Entry(sub, textvariable=self.audio).pack(side='left', fill='x', expand=True)
        ttk.Button(sub, text='Выбрать…', command=self.select_audio).pack(side='left', padx=(8, 0))
        ttk.Button(outer, text='Подготовить папку совещания', command=self.prepare).pack(anchor='w', pady=(7, 10))
        ttk.Separator(outer).pack(fill='x', pady=4)
        ttk.Label(outer, text='Этапы обработки (можно запускать отдельно):').pack(anchor='w', pady=6)
        self.buttons = []
        for idx, (label, _, _) in enumerate(STAGES):
            btn = ttk.Button(outer, text=label, command=lambda i=idx: self.run_stage(i))
            btn.pack(fill='x', pady=3)
            self.buttons.append(btn)
        sub = ttk.Frame(outer)
        sub.pack(fill='x', pady=8)
        ttk.Button(sub, text='5. Присвоить имена говорящим', command=self.assign_names).pack(side='left', fill='x', expand=True, padx=(0, 4))
        ttk.Button(sub, text='6. Очистить / объединить реплики', command=self.clean).pack(side='left', fill='x', expand=True, padx=(4, 0))
        ttk.Button(outer, text='Открыть папку совещания', command=self.open_folder).pack(anchor='w', pady=3)
        ttk.Label(outer, textvariable=self.status).pack(anchor='w', pady=5)
        ttk.Label(outer, text='Журнал выполнения:').pack(anchor='w')
        frame = ttk.Frame(outer)
        frame.pack(fill='both', expand=True)
        self.logbox = tk.Text(frame, wrap='word', font=('Consolas', 10), height=12)
        scrollbar = ttk.Scrollbar(frame, command=self.logbox.yview)
        self.logbox.configure(yscrollcommand=scrollbar.set)
        self.logbox.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        self.root.after(120, self.poll)

    def log(self, text):
        self.logbox.insert('end', str(text) + '\n')
        self.logbox.see('end')

    def date(self):
        d = self.meeting.get().strip()
        try:
            if datetime.date.fromisoformat(d).isoformat() != d:
                raise ValueError()
        except ValueError:
            raise ValueError('Дата должна иметь формат YYYY-MM-DD')
        return d

    def folder(self):
        return MEETINGS / self.date()

    def select_audio(self):
        filename = filedialog.askopenfilename(title='Выберите аудиофайл', filetypes=[('Аудио', '*.m4a *.wav *.mp3 *.flac *.aac *.ogg *.opus *.mp4'), ('Все файлы', '*.*')])
        if filename:
            self.audio.set(filename)

    def prepare(self):
        try:
            folder = self.folder()
            audio_dir = folder / 'audio'
            audio_dir.mkdir(parents=True, exist_ok=True)
            (folder / 'work').mkdir(exist_ok=True)
            (folder / 'result').mkdir(exist_ok=True)
            source = Path(self.audio.get().strip()) if self.audio.get().strip() else None
            if source:
                if not source.is_file() or source.suffix.lower() not in AUDIO_EXT:
                    raise ValueError('Выбранный аудиофайл не найден или имеет неподдерживаемый формат')
                existing = [p for p in audio_dir.iterdir() if p.is_file() and p.suffix.lower() in AUDIO_EXT]
                target = audio_dir / source.name
                if existing and (len(existing) != 1 or existing[0].resolve() != target.resolve()):
                    raise ValueError('В папке audio уже есть другой аудиофайл. Скрипты требуют ровно один.')
                if source.resolve() != target.resolve() and not target.exists():
                    shutil.copy2(source, target)
                    self.log(f'Аудио скопировано: {target}')
                else:
                    self.log(f'Аудио уже на месте: {target}')
            else:
                self.log('Папки подготовлены. Аудио не выбрано: используется уже лежащее в audio.')
            self.log(f'Совещание: {folder}')
            return True
        except Exception as exc:
            messagebox.showerror('Подготовка', str(exc))
            return False

    def run_stage(self, idx):
        if self.busy:
            return
        try:
            date = self.date()
            python_exe = DIARIZE_PYTHON if idx == 1 else WHISPER_PYTHON
            if not python_exe.is_file():
                raise ValueError(f'Не найден Python: {python_exe}')
            _, script, output = STAGES[idx]
            path = SCRIPTS / script
            if not path.is_file():
                raise ValueError(f'Не найден скрипт: {path}')
            audio_dir = self.folder() / 'audio'
            if not audio_dir.is_dir() or len([p for p in audio_dir.iterdir() if p.suffix.lower() in AUDIO_EXT]) != 1:
                raise ValueError('Сначала подготовьте совещание с одним аудиофайлом в папке audio.')
            if output and (self.folder() / 'work' / output).exists():
                messagebox.showinfo('Уже выполнено', f'Результат существует:\n{output}\nПовторный запуск не требуется. Файл не перезаписываем.')
                return
            if idx == 3 and (self.folder() / 'work' / 'speaker_samples').is_dir() and list((self.folder() / 'work' / 'speaker_samples').glob('*.wav')):
                messagebox.showinfo('Уже выполнено', 'Образцы голосов уже существуют. Не перезаписываем.')
                return
            args = [str(python_exe), '-u', str(path), date]
            self.log(f'Окружение Python: {python_exe}')
            if idx == 1:
                n = int(self.speakers.get())
                if n < 1 or n > 50:
                    raise ValueError('Количество участников: от 1 до 50')
                args.append(str(n))
            self.busy = True
            self.status.set('Выполняется: ' + STAGES[idx][0])
            self.log('\n=== ' + STAGES[idx][0] + ' ===')
            for button in self.buttons:
                button.configure(state='disabled')
            threading.Thread(target=self.worker, args=(args,), daemon=True).start()
        except Exception as exc:
            messagebox.showerror('Запуск', str(exc))

    def worker(self, args):
        try:
            creationflags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
            proc = subprocess.Popen(args, cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', bufsize=1, creationflags=creationflags)
            for line in proc.stdout:
                self.q.put(('line', line.rstrip('\r\n')))
            code = proc.wait()
            self.q.put(('done', code))
        except Exception as exc:
            self.q.put(('error', str(exc)))

    def poll(self):
        try:
            while True:
                kind, value = self.q.get_nowait()
                if kind == 'line':
                    self.log(value)
                else:
                    self.busy = False
                    for btn in self.buttons:
                        btn.configure(state='normal')
                    if kind == 'done':
                        self.status.set('Завершено' if value == 0 else f'Ошибка, код {value}')
                        self.log(f'=== Код завершения: {value} ===')
                    else:
                        self.status.set('Ошибка запуска')
                        self.log('ОШИБКА: ' + value)
        except queue.Empty:
            pass
        self.root.after(120, self.poll)

    def assign_names(self):
        try:
            work = self.folder() / 'work'
            src = work / 'transcript_speakers.txt'
            if not src.is_file():
                raise ValueError('Сначала выполните этап 3: объединение текста и голосов.')
            dest = self.folder() / 'result' / 'transcript_named.txt'
            if dest.exists():
                raise ValueError('Именованный текст уже существует. Файл не перезаписываем.')
            content = src.read_text(encoding='utf-8-sig')
            ids = sorted(set(re.findall(r'SPEAKER_\d+', content)))
            if not ids:
                raise ValueError('В тексте не найдены идентификаторы SPEAKER_XX.')
            win = tk.Toplevel(self.root)
            win.title('Присвоение имён')
            win.geometry('460x' + str(min(720, 130 + 37 * len(ids))))
            win.transient(self.root)
            ttk.Label(win, text='Прослушайте образцы и введите имена. Пустое поле = оставить SPEAKER_XX.', wraplength=425).pack(padx=12, pady=12)
            fields = {}
            for speaker in ids:
                row = ttk.Frame(win)
                row.pack(fill='x', padx=12, pady=3)
                ttk.Label(row, text=speaker, width=15).pack(side='left')
                entry = ttk.Entry(row)
                entry.pack(side='left', fill='x', expand=True)
                fields[speaker] = entry
            def save():
                mapping = {key: entry.get().strip() for key, entry in fields.items() if entry.get().strip()}
                if any('\n' in name or '\r' in name for name in mapping.values()):
                    messagebox.showerror('Ошибка', 'Имя не может содержать перевод строки', parent=win)
                    return
                dest.parent.mkdir(parents=True, exist_ok=True)
                named = re.sub(r'SPEAKER_\d+', lambda m: mapping.get(m.group(), m.group()), content)
                dest.write_text(named, encoding='utf-8')
                self.log(f'Именованный текст: {dest}')
                win.destroy()
            ttk.Button(win, text='Сохранить именованный текст', command=save).pack(pady=14)
        except Exception as exc:
            messagebox.showerror('Имена', str(exc))

    def clean(self):
        try:
            folder = self.folder() / 'result'
            src = folder / 'transcript_named.txt'
            dest = folder / 'transcript_clean.txt'
            if not src.exists():
                raise ValueError('Сначала присвойте имена говорящим (этап 5).')
            if dest.exists():
                raise ValueError('Очищенный текст уже существует. Файл не перезаписываем.')
            text = src.read_text(encoding='utf-8-sig')
            pat = re.compile(r'^\[(\d+:\d+:\d+(?:\.\d+)?)\s*-->\s*(\d+:\d+:\d+(?:\.\d+)?)\]\s*(.*?):\s*(.*)$')
            segments = []
            def seconds(s):
                h, m, sec = s.split(':')
                return int(h) * 3600 + int(m) * 60 + float(sec)
            for line in text.splitlines():
                match = pat.match(line)
                if match:
                    start, end, name, speech = match.groups()
                    if segments and segments[-1]['name'] == name and 0 <= seconds(start) - seconds(segments[-1]['end']) <= 2:
                        segments[-1]['end'] = end
                        segments[-1]['speech'] += ' ' + speech
                    else:
                        segments.append(dict(start=start, end=end, name=name, speech=speech))
            if not segments:
                raise ValueError('Не удалось распознать строки с таймкодами и говорящими. Проверьте формат transcript_named.txt.')
            dest.write_text('\n'.join(f"[{s['start']} --> {s['end']}] {s['name']}: {s['speech']}" for s in segments) + '\n', encoding='utf-8')
            self.log(f'Готово: {dest} ({len(segments)} реплик)')
            messagebox.showinfo('Готово', f'Итоговый файл:\n{dest}')
        except Exception as exc:
            messagebox.showerror('Очистка', str(exc))

    def open_folder(self):
        try:
            folder = self.folder()
            if not folder.is_dir():
                raise ValueError('Папка совещания пока не создана')
            os.startfile(str(folder))
        except Exception as exc:
            messagebox.showerror('Папка', str(exc))

if __name__ == '__main__':
    if os.name != 'nt':
        print('Приложение предназначено для Windows.')
        sys.exit(1)
    root = tk.Tk()
    App(root)
    root.mainloop()
