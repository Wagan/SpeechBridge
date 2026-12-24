"""Run directly on Windows. Never switch to the temporary desktop."""
import ctypes
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def private_desktop():
    user = ctypes.windll.user32
    user.SetProcessDPIAware()
    user.CreateDesktopW.restype = ctypes.c_void_p
    desktop = user.CreateDesktopW(f'SpeechBridgeTest{os.getpid()}', None, None, 0, 0x1ff, None)
    if not desktop or not user.SetThreadDesktop(ctypes.c_void_p(desktop)):
        raise ctypes.WinError()


def children(parent):
    for child in parent.winfo_children():
        yield child
        yield from children(child)


def check_size(parent, hidden=None):
    for widget in children(parent):
        if hidden and str(widget).startswith(str(hidden) + '.'):
            continue
        if widget.winfo_class() in ('Button', 'Label', 'TButton', 'TLabel', 'TSpinbox'):
            assert widget.winfo_ismapped(), str(widget)
            assert widget.winfo_width() >= widget.winfo_reqwidth(), (
                str(widget), widget.winfo_width(), widget.winfo_reqwidth())
            assert widget.winfo_height() >= widget.winfo_reqheight(), (
                str(widget), widget.winfo_height(), widget.winfo_reqheight())


def exercise(temp, dpi):
    import tkinter as tk
    from tkinter import ttk
    from scripts import speech_gui, i18n

    root = tk.Tk()
    errors = []
    root.report_callback_exception = lambda *exc: errors.append(str(exc[1]))
    root.tk.call('tk', 'scaling', dpi / 72)
    app = speech_gui.App(root)
    app.meeting.set('2000-01-01')
    meeting = temp / str(dpi)
    work = meeting / 'work'
    work.mkdir(parents=True)
    (work / 'transcript_speakers.txt').write_text(''.join(
        f'[00:00:00 --> 00:00:01] SPEAKER_{i:02}: Test\n' for i in range(50)), encoding='utf8')
    outputs = []
    with patch.object(app, 'folder', return_value=meeting), \
            patch.object(speech_gui.messagebox, 'showinfo'), \
            patch.object(speech_gui.messagebox, 'showerror', side_effect=AssertionError):
        for code in ('hy', 'ru', 'en'):
            app.languages[code].invoke()
            for width, height in ((1120, 748), (980, 684), (760, 540)):
                root.geometry(f'{width}x{height}')
                root.update()
                check_size(root, app.empty if app.events else None)
            assert i18n.load_language() == code
            assert app.strings['setup'].get() == i18n.CATALOGS[code]['setup']
            assert app.meeting.get() == '2000-01-01'
            for open_dialog in (app.about, app.assign_names):
                open_dialog()
                root.update()
                dialog = root.grab_current()
                assert isinstance(dialog, tk.Toplevel)
                check_size(dialog)
                entries = [item for item in children(dialog) if isinstance(item, ttk.Entry)]
                if entries:
                    assert len(entries) == 50
                    canvas = next(item for item in children(dialog) if isinstance(item, tk.Canvas))
                    canvas.yview_moveto(1)
                    root.update()
                    last = entries[-1]
                    y = last.winfo_rooty() - canvas.winfo_rooty()
                    assert 0 <= y <= canvas.winfo_height() - last.winfo_height(), y
                    last.insert(0, 'Փորձ')
                    next(item for item in children(dialog) if isinstance(item, ttk.Button)).invoke()
                    app.clean()
                    result = meeting / 'result'
                    files = [result / name for name in ('transcript_named.txt', 'transcript_clean.txt')]
                    outputs.append(tuple(path.read_bytes() for path in files))
                    for path in files:
                        assert 'Փորձ: Test' in path.read_text(encoding='utf8')
                        assert 'SPEAKER_00: Test' in path.read_text(encoding='utf8')
                        path.unlink()
                else:
                    dialog.destroy()
        assert len(outputs) == 3 and len(set(outputs)) == 1
        app.worker_line('Загрузка Whisper large-v3...')
        app.worker_line('[██░░] 50%  segmentation')
        app.set_status('running')
        app.languages['hy'].invoke()
        root.update()
        assert app.t('w.load') in app.logbox.get('1.0', 'end')
        assert app.t('running') in app.status.get()
        assert app.progress['value'] == 50
        assert not errors, errors
    root.destroy()
    restarted = tk.Tk()
    assert speech_gui.App(restarted).language == 'hy'
    restarted.update()
    restarted.destroy()
    print(f'{dpi} DPI OK')


if __name__ == '__main__':
    private_desktop()
    sys.path.insert(0, str(ROOT))
    with tempfile.TemporaryDirectory(dir=ROOT) as folder, patch.dict(os.environ, LOCALAPPDATA=folder):
        for scale in (96, 120, 144):
            exercise(Path(folder), scale)
