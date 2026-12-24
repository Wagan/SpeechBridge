"""UI language and presentation of the original Russian worker output."""
import ctypes
import json
import os
from pathlib import Path
import re
from string import Formatter

LANGUAGES = {'hy': 'Հայերեն', 'en': 'English', 'ru': 'Русский'}
LOCALES = Path(__file__).resolve().parents[1] / 'locales'
CATALOGS = {code: json.loads((LOCALES / f'{code}.json').read_text(encoding='utf8'))
            for code in LANGUAGES}


def windows_language():
    if os.name == 'nt':
        primary = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3ff
        return {0x2b: 'hy', 0x19: 'ru'}.get(primary, 'en')
    return 'en'


def settings_path():
    return Path(os.environ.get('LOCALAPPDATA') or Path.home()) / 'SpeechBridge' / 'ui.json'


def load_language():
    try:
        data = json.loads(settings_path().read_text(encoding='utf8'))
        if isinstance(data, dict) and data.get('language') in tuple(LANGUAGES):
            return data['language']
    except (OSError, ValueError):
        pass
    return windows_language()


def save_language(code):
    if code not in LANGUAGES:
        raise ValueError(code)
    path = settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({'language': code}), encoding='utf8')


def worker_pattern(template):
    # Match entire lines, letting the legacy workers align values with extra spaces.
    parts = []
    for literal, field, _, _ in Formatter().parse(template):
        parts.append(re.escape(literal).replace(r'\ ', ' +'))
        if field:
            parts.append(f'(?P<{field}>.+)')
    return re.compile(''.join(parts))


WORKER_LINES = [(key, worker_pattern(value)) for key, value in CATALOGS['ru'].items()
                if key.startswith('w.')]
PROGRESS = re.compile(r'^\[[█░]+\]\s*([\d.]+)%\s*(.*)$')


def worker_event(line):
    """Return a message key and arguments, keeping unknown library output verbatim."""
    text = re.sub(r'^(FileNotFoundError|RuntimeError): ', '', line)
    for key, pattern in WORKER_LINES:
        match = pattern.fullmatch(text)
        if match:
            return key, match.groupdict()
    return None, {'text': line}
