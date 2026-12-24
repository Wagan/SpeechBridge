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
from tkinter import ttk, filedialog, messagebox

if __package__:
    from .presentation import Presentation, STEPS, WHITE, scroll_area
else:
    from presentation import Presentation, STEPS, WHITE, scroll_area

ROOT = Path(__file__).resolve().parents[1]
MEETINGS = ROOT / 'meetings'
SCRIPTS = ROOT / 'scripts'
WHISPER_PYTHON = Path(os.environ.get("SPEECHBRIDGE_WHISPER_ENV", ROOT / "whisper-env")) / 'Scripts' / 'python.exe'
DIARIZE_PYTHON = Path(os.environ.get("SPEECHBRIDGE_DIARIZE_ENV", ROOT / "diarize-env")) / 'Scripts' / 'python.exe'
AUDIO_EXT = {'.m4a', '.wav', '.mp3', '.flac', '.aac', '.ogg', '.opus', '.mp4'}
STAGES = [
    ('transcribe', 'transcribe_full.py', 'transcript_raw.txt'),
    ('diarize', 'diarize_full.py', 'diarization_raw.txt'),
    ('merge', 'merge_transcript.py', 'transcript_speakers.txt'),
    ('samples', 'extract_speaker_samples.py', None),
]

class App(Presentation):
    def __init__(self, root):
        self.root = root
        self.q = queue.Queue()
        self.busy = False
        self.meeting = tk.StringVar(value=datetime.date.today().isoformat())
        self.audio = tk.StringVar()
        self.speakers = tk.StringVar(value='9')
        self.status = tk.StringVar()
        self.buttons = []
        self.inputs = []
        self.progress_info = None
        self.build()
        self.poll_id = root.after(120, self.poll)
        root.bind('<Destroy>', self.shutdown, add='+')

    def shutdown(self, event):
        if event.widget is self.root:
            self.root.after_cancel(self.poll_id)

    def date(self):
        d = self.meeting.get().strip()
        try:
            if datetime.date.fromisoformat(d).isoformat() != d:
                raise ValueError()
        except ValueError:
            raise ValueError(self.t('invalidDate'))
        return d

    def folder(self):
        return MEETINGS / self.date()

    def select_audio(self):
        filename = filedialog.askopenfilename(title=self.t('choose'), filetypes=[(self.t('audio'), '*.m4a *.wav *.mp3 *.flac *.aac *.ogg *.opus *.mp4'), (self.t('all'), '*.*')])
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
                    raise ValueError(self.t('badAudio'))
                existing = [p for p in audio_dir.iterdir() if p.is_file() and p.suffix.lower() in AUDIO_EXT]
                target = audio_dir / source.name
                if existing and (len(existing) != 1 or existing[0].resolve() != target.resolve()):
                    raise ValueError(self.t('otherAudio'))
                if source.resolve() != target.resolve() and not target.exists():
                    shutil.copy2(source, target)
                    self.log('copied', path=target)
                else:
                    self.log('inPlace', path=target)
            else:
                self.log('reuse')
            self.log('prepared', path=folder)
            return True
        except Exception as exc:
            messagebox.showerror(self.t('error'), str(exc))
            return False

    def run_stage(self, idx):
        if self.busy:
            return
        try:
            date = self.date()
            python_exe = DIARIZE_PYTHON if idx == 1 else WHISPER_PYTHON
            if not python_exe.is_file():
                raise ValueError(self.t('noPython', path=python_exe))
            _, script, output = STAGES[idx]
            path = SCRIPTS / script
            if not path.is_file():
                raise ValueError(self.t('noScript', path=path))
            audio_dir = self.folder() / 'audio'
            if not audio_dir.is_dir() or len([p for p in audio_dir.iterdir() if p.suffix.lower() in AUDIO_EXT]) != 1:
                raise ValueError(self.t('needAudio'))
            if output and (self.folder() / 'work' / output).exists():
                messagebox.showinfo(self.t('done'), self.t('exists', path=output))
                return
            if idx == 3 and (self.folder() / 'work' / 'speaker_samples').is_dir() and list((self.folder() / 'work' / 'speaker_samples').glob('*.wav')):
                messagebox.showinfo(self.t('done'), self.t('clipsExist'))
                return
            args = [str(python_exe), '-u', str(path), date]
            self.log('python', path=python_exe)
            if idx == 1:
                try:
                    n = int(self.speakers.get())
                except ValueError:
                    raise ValueError(self.t('badCount')) from None
                if n < 1 or n > 50:
                    raise ValueError(self.t('badCount'))
                args.append(str(n))
            self.busy = True
            self.set_status('running')
            self.log(STEPS[idx])
            self.progress['value'] = 0
            self.progress_info = None
            self.detail.configure(text='')
            for control in self.buttons + self.inputs:
                control.configure(state='disabled')
            threading.Thread(target=self.worker, args=(args,), daemon=True).start()
        except Exception as exc:
            if self.busy:
                self.finish()
            messagebox.showerror(self.t('error'), str(exc))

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

    def finish(self):
        self.busy = False
        for control in self.buttons + self.inputs:
            control.configure(state='normal')
        self.progress_info = None
        self.detail.configure(text='')
        self.set_status('error')

    def poll(self):
        try:
            for _ in range(100):
                kind, value = self.q.get_nowait()
                if kind == 'line':
                    self.worker_line(value)
                else:
                    self.finish()
                    if kind == 'done':
                        if value == 0:
                            self.set_status('done')
                            self.progress['value'] = 100
                        else:
                            self.set_status('failed', n=value)
                        self.log('exit', n=value)
                    else:
                        self.log('launchError', reason=value)
        except queue.Empty:
            pass
        self.poll_id = self.root.after(120, self.poll)

    def assign_names(self):
        try:
            work = self.folder() / 'work'
            src = work / 'transcript_speakers.txt'
            if not src.is_file():
                raise ValueError(self.t('needMerge'))
            dest = self.folder() / 'result' / 'transcript_named.txt'
            if dest.exists():
                raise ValueError(self.t('exists', path=dest))
            content = src.read_text(encoding='utf-8-sig')
            ids = sorted(set(re.findall(r'SPEAKER_\d+', content)))
            if not ids:
                raise ValueError(self.t('noLabels'))
            win = tk.Toplevel(self.root, bg=WHITE, padx=16, pady=14)
            win.title(self.t('names'))
            win.transient(self.root)
            win.grab_set()
            win.bind('<Escape>', lambda e: win.destroy())
            height = min(self.root.winfo_screenheight()-100, self.px(235 + 50*len(ids)))
            win.geometry(f'{self.px(510)}x{height}')
            win.minsize(self.px(450), self.px(260))
            ttk.Label(win, text=self.t('nameHint'), wraplength=self.px(400)).pack(pady=(0, 10))
            footer = ttk.Frame(win)
            footer.pack(side='bottom', fill='x')
            rows = scroll_area(win, 1, self.px(52*len(ids)))
            fields = {}
            for speaker in ids:
                row = ttk.Frame(rows)
                row.pack(fill='x', padx=12, pady=3)
                ttk.Label(row, text=speaker, width=15).pack(side='left')
                entry = ttk.Entry(row, font=self.normal)
                entry.pack(side='left', fill='x', expand=True)
                fields[speaker] = entry
            def save():
                mapping = {key: entry.get().strip() for key, entry in fields.items() if entry.get().strip()}
                if any('\n' in name or '\r' in name for name in mapping.values()):
                    messagebox.showerror(self.t('error'), self.t('newline'), parent=win)
                    return
                named = re.sub(r'SPEAKER_\d+', lambda m: mapping.get(m.group(), m.group()), content)
                try:
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    with dest.open('x', encoding='utf-8') as target:
                        target.write(named)
                except OSError as exc:
                    messagebox.showerror(self.t('error'), str(exc), parent=win)
                    return
                self.log('named', path=dest)
                win.destroy()
            ttk.Button(footer, text=self.t('save'), command=save, style='Go.TButton').pack(pady=(12, 0))
        except Exception as exc:
            messagebox.showerror(self.t('error'), str(exc))

    def clean(self):
        try:
            folder = self.folder() / 'result'
            src = folder / 'transcript_named.txt'
            dest = folder / 'transcript_clean.txt'
            if not src.exists():
                raise ValueError(self.t('needNames'))
            if dest.exists():
                raise ValueError(self.t('exists', path=dest))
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
                raise ValueError(self.t('badText'))
            dest.write_text('\n'.join(f"[{s['start']} --> {s['end']}] {s['name']}: {s['speech']}" for s in segments) + '\n', encoding='utf-8')
            self.log('cleaned', path=dest, n=len(segments))
            messagebox.showinfo(self.t('done'), self.t('final', path=dest))
        except Exception as exc:
            messagebox.showerror(self.t('error'), str(exc))

    def open_folder(self):
        try:
            folder = self.folder()
            if not folder.is_dir():
                raise ValueError(self.t('noFolder'))
            os.startfile(str(folder))
        except Exception as exc:
            messagebox.showerror(self.t('error'), str(exc))

if __name__ == '__main__':
    if os.name != 'nt':
        print('Приложение предназначено для Windows.')
        sys.exit(1)
    import ctypes
    ctypes.windll.user32.SetProcessDPIAware()
    root = tk.Tk()
    App(root)
    root.mainloop()
