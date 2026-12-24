"""SpeechBridge desktop presentation. No inference or transcript formatting here."""
from collections import deque
from pathlib import Path
import re
import tkinter as tk
from tkinter import ttk, messagebox
import webbrowser

if __package__:
    from . import i18n
else:
    import i18n

VERSION = '0.1.1'
ASSETS = Path(__file__).resolve().parents[1] / 'assets' / 'branding'
NAVY, BLUE, TEAL = '#0A1A35', '#0B3D91', '#00B5C2'
MUTED, BORDER, BG = '#5A6B82', '#E2E8F0', '#F3F6FA'
WHITE = '#FFFFFF'
STEPS = ('transcribe', 'diarize', 'merge', 'samples', 'names', 'clean')


def scroll_area(parent, width, height):
    """Expand to fill the viewport, with scrollbars for smaller displays."""
    viewport = tk.Frame(parent, bg=parent.cget('background'))
    viewport.pack(fill='both', expand=True)
    view = tk.Canvas(viewport, bg=viewport['bg'], highlightthickness=0, width=1, height=1)
    view.grid(sticky='nsew')
    viewport.columnconfigure(0, weight=1)
    viewport.rowconfigure(0, weight=1)
    y = ttk.Scrollbar(viewport, command=view.yview)
    x = ttk.Scrollbar(viewport, command=view.xview, orient='horizontal')
    view.configure(yscrollcommand=y.set, xscrollcommand=x.set)
    body = tk.Frame(view, bg=view['bg'])
    item = view.create_window(0, 0, window=body, anchor='nw')

    def resize(event):
        w, h = max(width, event.width), max(height, event.height)
        view.itemconfigure(item, width=w, height=h)
        view.configure(scrollregion=(0, 0, w, h))
        if event.height < height:
            y.grid(row=0, column=1, sticky='ns')
        else:
            y.grid_remove()
        if event.width < width:
            x.grid(row=1, column=0, sticky='ew')
        else:
            x.grid_remove()

    view.bind('<Configure>', resize)
    return body


class Presentation:
    language = 'en'
    status_event = ('ready', {})

    def t(self, key, **values):
        if key is None:
            return values['text']
        return i18n.CATALOGS[self.language][key].format(**values)

    def px(self, n):
        return round(n * self.scale)

    def build(self):
        root = self.root
        self.scale = max(1, root.winfo_fpixels('1i') / 96)
        p = self.px
        self.language = i18n.load_language()
        self.events = deque(maxlen=2000)
        self.strings = {key: tk.StringVar(root) for key in i18n.CATALOGS['en']}
        self.images = {f.stem: tk.PhotoImage(file=str(f)) for f in ASSETS.glob('*.png')}
        root.iconphoto(True, *(self.images[f'bridge-{s}'] for s in (32, 64, 128, 256)))
        root.title('SpeechBridge')
        root.configure(bg=BG)
        root.geometry(f'{min(p(1120), root.winfo_screenwidth()-60)}x'
                      f'{min(p(748), root.winfo_screenheight()-100)}')
        root.minsize(620, 420)
        self.normal = ('Segoe UI', -p(15))
        self.strong = ('Segoe UI', -p(15), 'bold')
        self.small = ('Segoe UI', -p(14))
        self.heading = ('Georgia', -p(21), 'bold')
        root.option_add('*Font', self.normal)
        style = ttk.Style(root)
        style.theme_use('clam')
        style.configure('.', font=self.normal, foreground=NAVY, background=WHITE)
        for widget in ('TEntry', 'TSpinbox'):
            style.configure(widget, padding=p(8), fieldbackground=WHITE, bordercolor='#B9C9DB',
                            lightcolor=WHITE, darkcolor=WHITE, arrowsize=p(14))
            style.map(widget, bordercolor=[('focus', BLUE)])
        style.configure('TButton', background=WHITE, foreground=BLUE, font=self.strong,
                        padding=(p(12), p(8)), borderwidth=1, bordercolor='#C3D2E4',
                        lightcolor=WHITE, darkcolor=WHITE, relief='flat')
        style.map('TButton', background=[('pressed', '#D6E4F5'), ('active', '#EDF5FE')],
                  foreground=[('disabled', MUTED)], bordercolor=[('focus', BLUE)])
        for name, bg, fg, hover in [
                ('Browse', '#EAF1FC', BLUE, '#D6E4F5'),
                ('Go', TEAL, '#04323A', '#18C6CF'), ('Link', WHITE, BLUE, '#EDF5FE'),
                ('Nav', NAVY, WHITE, '#20395C'), ('Lang', '#192F51', WHITE, '#2B476B'),
                ('Selected', TEAL, '#04323A', '#18C6CF')]:
            style.configure(name+'.TButton', background=bg, foreground=fg, borderwidth=0,
                            padding=(p(12), p(9)), focuscolor=fg)
            style.map(name+'.TButton', background=[('pressed', hover), ('active', hover)])
        style.configure('Horizontal.TProgressbar', troughcolor=BORDER, background=TEAL,
                        borderwidth=0, bordercolor=BORDER, lightcolor=TEAL, darkcolor=TEAL)
        page = scroll_area(root, p(980), p(684))
        self.header(page)
        footer = tk.Frame(page, bg=BG)
        footer.pack(side='bottom', fill='x', padx=p(28), pady=(0, p(14)))
        self.label(footer, 'recognition', color=MUTED, font=self.small).pack(side='left')
        self.label(footer, text=f'Magnetoring LLC   ·   SpeechBridge v{VERSION}',
                   color=MUTED, font=self.small).pack(side='right')
        self.setup(page)
        panels = tk.Frame(page, bg=BG)
        panels.pack(fill='both', expand=True, padx=p(26), pady=p(18))
        panels.rowconfigure(0, weight=1)
        for col in (0, 1):
            panels.columnconfigure(col, weight=1, uniform='column')
        left = self.card(panels)
        left.grid(row=0, column=0, sticky='nsew', padx=(0, p(9)))
        right = self.card(panels)
        right.grid(row=0, column=1, sticky='nsew', padx=(p(9), 0))
        self.steps(left)
        self.activity(right)
        self.translate()

    def label(self, parent, key=None, *, font=None, color=NAVY, **kw):
        if key:
            kw['textvariable'] = self.strings[key]
        kw.setdefault('padx', 0)
        return tk.Label(parent, font=font or self.normal, bg=parent['bg'], fg=color,
                        bd=0, pady=0, **kw)

    def button(self, parent, key, command, style='TButton', icon=None):
        opts = {'image': self.images[icon], 'compound': 'left'} if icon else {}
        return ttk.Button(parent, textvariable=self.strings[key], command=command,
                          style=style, cursor='hand2', width=-1, **opts)

    def card(self, parent):
        return tk.Frame(parent, bg=WHITE, highlightbackground=BORDER,
                        highlightthickness=1, padx=self.px(20), pady=self.px(15))

    def title(self, parent, key, icon):
        return self.label(parent, key, font=self.heading, image=self.images[icon],
                          compound='left', padx=self.px(5))

    def header(self, parent):
        p = self.px
        bar = tk.Frame(parent, bg=NAVY, padx=p(28), pady=p(16))
        bar.pack(fill='x')
        # The product icon is also the fallback in source-only deployments.
        logo = self.images.get('magnetoring-white')
        self.brand = (logo.subsample(max(1, round(logo.width()/p(48)))) if logo
                      else self.images['bridge-64'])
        self.label(bar, image=self.brand).pack(side='left', padx=(0, p(14)))
        self.label(bar, text='SpeechBridge', color=WHITE,
                   font=('Georgia', -p(29), 'bold')).pack(side='left')
        self.button(bar, 'about', self.about, 'Nav.TButton', 'info').pack(side='right')
        tk.Frame(bar, bg='#405675', width=1, height=p(25)).pack(side='right', padx=p(14))
        group = tk.Frame(bar, bg=NAVY)
        group.pack(side='right')
        self.languages = {}
        for code, name in i18n.LANGUAGES.items():
            btn = ttk.Button(group, text=name, width=-1, cursor='hand2',
                             command=lambda lang=code: self.switch(lang))
            btn.pack(side='left')
            self.languages[code] = btn

    def setup(self, page):
        p = self.px
        panel = self.card(page)
        panel.pack(fill='x', padx=p(26), pady=(p(20), 0))
        top = tk.Frame(panel, bg=WHITE)
        top.pack(fill='x')
        self.title(top, 'setup', 'file').pack(side='left')
        self.button(top, 'folder', self.open_folder, 'Link.TButton', 'folder').pack(side='right')
        row = tk.Frame(panel, bg=WHITE)
        row.pack(fill='x', pady=(p(8), p(5)))
        row.columnconfigure(2, weight=1)
        for col, key in enumerate(('date', 'count', 'audio')):
            self.label(row, key, color=MUTED, font=self.small).grid(
                row=0, column=col, sticky='w', padx=(0, p(18)), pady=(0, p(6)))
        for col, widget in enumerate((
                ttk.Entry(row, font=self.normal, textvariable=self.meeting, width=14),
                ttk.Spinbox(row, font=self.normal, from_=1, to=50, width=9, textvariable=self.speakers),
                ttk.Entry(row, font=self.normal, textvariable=self.audio, width=5),
                self.button(row, 'browse', self.select_audio, 'Browse.TButton'),
                self.button(row, 'prepare', self.prepare, 'Go.TButton', 'check'))):
            widget.grid(row=1, column=col, sticky='nsew', padx=(0, p(10) if col < 4 else 0))
            if col < 3:
                self.inputs.append(widget)
            else:
                self.buttons.append(widget)

    def steps(self, panel):
        p = self.px
        self.title(panel, 'steps', 'layers').pack(anchor='w', pady=(p(3), p(12)))
        rows = tk.Frame(panel, bg=WHITE)
        rows.pack(fill='both', expand=True)
        rows.columnconfigure(0, weight=1)
        for i, key in enumerate(STEPS):
            rows.rowconfigure(i, weight=1, uniform='row')
            row = tk.Frame(rows, bg=WHITE)
            row.grid(row=i, column=0, sticky='nsew')
            tk.Frame(row, bg=BORDER, height=1).pack(fill='x')
            action = (lambda n=i: self.run_stage(n)) if i < 4 else (self.assign_names, self.clean)[i-4]
            button = tk.Button(row, textvariable=self.strings[key], anchor='w', command=action,
                               font=self.strong, bg=WHITE, activebackground='#EDF5FE', fg=NAVY,
                               activeforeground=BLUE, disabledforeground=MUTED, relief='flat',
                               bd=0, padx=p(54), highlightthickness=1, highlightbackground=WHITE,
                               highlightcolor=BLUE, cursor='hand2')
            button.pack(fill='both', expand=True)
            self.buttons.append(button)
            badge = tk.Label(button, text=str(i+1), bg='#EAF1FC', fg=BLUE, font=self.strong)
            badge.place(x=p(7), rely=.5, anchor='w', width=p(30), height=p(30))
            arrow = self.label(button, image=self.images['arrow'])
            arrow.place(relx=1, x=-p(8), rely=.5, anchor='e')
            for item in (badge, arrow):
                item.bind('<Button-1>', lambda event, b=button: b.invoke())
            button.bind('<Enter>', lambda e: e.widget.configure(bg='#EDF5FE'))
            button.bind('<Leave>', lambda e: e.widget.configure(bg=WHITE))

    def activity(self, panel):
        p = self.px
        top = tk.Frame(panel, bg=WHITE)
        top.pack(fill='x', pady=(p(3), p(15)))
        self.title(top, 'log', 'log').pack(side='left')
        self.indicator = self.label(top, textvariable=self.status, font=self.small, color='#05676F')
        self.indicator.pack(side='right')
        track = tk.Frame(panel, bg=BORDER, height=p(6))
        track.pack(fill='x')
        self.progress = ttk.Progressbar(track, maximum=100)
        self.progress.place(relwidth=1, relheight=1)
        content = tk.Frame(panel, bg=WHITE)
        content.pack(fill='both', expand=True, pady=(p(10), 0))
        self.detail = self.label(content, color=MUTED, font=self.small, wraplength=p(390))
        self.detail.pack(anchor='w')
        self.logbox = tk.Text(content, width=1, height=1, font=self.small, wrap='word',
                              fg=NAVY, bd=0, padx=4, spacing3=4, state='disabled')
        scroll = ttk.Scrollbar(content, command=self.logbox.yview)
        scroll.pack(side='right', fill='y')
        self.logbox.configure(yscrollcommand=scroll.set)
        self.logbox.pack(fill='both', expand=True)
        self.empty = tk.Frame(content, bg=WHITE)
        self.empty.place(relwidth=1, relheight=1)
        center = tk.Frame(self.empty, bg=WHITE)
        center.place(relx=.5, rely=.48, anchor='center')
        self.label(center, image=self.images['wave']).pack()
        self.label(center, 'empty', font=self.strong).pack(pady=(p(12), p(6)))
        self.label(center, 'hint', color=MUTED, wraplength=p(340)).pack()

    def switch(self, code):
        self.language = code
        self.translate()
        try:
            i18n.save_language(code)
        except OSError:
            messagebox.showwarning(self.t('error'), self.t('settingsError'), parent=self.root)

    def translate(self):
        for key, var in self.strings.items():
            var.set(i18n.CATALOGS[self.language][key])
        for code, button in self.languages.items():
            button.configure(style='Selected.TButton' if self.language == code else 'Lang.TButton')
        key, args = self.status_event
        self.set_status(key, **args)
        self.show_progress()
        if self.events:
            self.render_log(clear=True)

    def set_status(self, key, **args):
        self.status_event = key, args
        self.status.set('●  ' + self.t(key, **args))
        if hasattr(self, 'indicator'):
            failed = key in ('error', 'failed')
            self.indicator.configure(fg='#AB3034' if failed else '#05676F')

    def log(self, key, **args):
        self.events.append((key, args))
        self.render_log()

    def render_log(self, clear=False):
        self.empty.place_forget()
        box = self.logbox
        box.configure(state='normal')
        if clear:
            box.delete('1.0', 'end')
            records = self.events
        else:
            records = [self.events[-1]]
            if int(box.index('end-1c').split('.')[0]) > self.events.maxlen:
                box.delete('1.0', '2.0')
        for key, args in records:
            box.insert('end', self.t(key, **args) + '\n')
        box.configure(state='disabled')
        box.see('end')

    def worker_line(self, line):
        if not line.strip():
            return
        match = i18n.PROGRESS.fullmatch(line)
        if match:
            percent, info = match.groups()
            self.progress['value'] = float(percent)
            self.progress_info = (percent, info)
            self.show_progress()
        else:
            key, args = i18n.worker_event(line)
            self.log(key, **args)

    def show_progress(self):
        if self.progress_info:
            percent, info = self.progress_info
            info = re.sub(r'осталось ~(\S+)', lambda m: self.t('remaining', time=m[1]), info)
            self.detail.configure(text=f'{percent}%   {info}')

    def about(self):
        win = tk.Toplevel(self.root, bg=WHITE, padx=self.px(26), pady=self.px(22))
        win.title(self.t('about'))
        win.transient(self.root)
        win.grab_set()
        win.bind('<Escape>', lambda e: win.destroy())
        self.label(win, text=f'SpeechBridge   v{VERSION}', font=self.heading,
                   image=self.images['bridge-64'], compound='left', padx=8).grid(
                       row=0, columnspan=2, pady=(0, 16))
        for i, (key, value) in enumerate((
                ('developer', 'Magnetoring LLC (Armenia)'), ('author', 'Vagan Sarukhanov'),
                ('contact', 'vagan@magnetoring.am'), ('license', 'Apache License 2.0')), 1):
            self.label(win, key, color=MUTED).grid(row=i, column=0, sticky='w', padx=(0, 22), pady=4)
            self.label(win, text=value).grid(row=i, column=1, sticky='w')
        self.button(win, 'website', lambda: webbrowser.open('https://www.magnetoring.am/en/'),
                    'Link.TButton').grid(row=5, column=0, pady=12)
        ttk.Button(win, text='GitHub', style='Link.TButton', cursor='hand2',
                   command=lambda: webbrowser.open('https://github.com/Wagan/SpeechBridge')).grid(
                       row=5, column=1)
        self.button(win, 'close', win.destroy, 'Go.TButton').grid(row=6, columnspan=2)
