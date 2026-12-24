"""Catalog and worker contracts, with no GUI or system settings changes."""
import ast
import json
import tempfile
from string import Formatter
import unittest
from unittest.mock import patch, Mock

from scripts import i18n, speech_gui


class LocaleTests(unittest.TestCase):
    def test_catalogs(self):
        def fields(strings):
            return {key: sorted(f for _, f, _, _ in Formatter().parse(text) if f)
                    for key, text in strings.items()}

        self.assertEqual(set(i18n.CATALOGS), {'en', 'hy', 'ru'})
        for code, catalog in i18n.CATALOGS.items():
            self.assertEqual(fields(catalog), fields(i18n.CATALOGS['en']))
            self.assertTrue(all(v.strip() and '\ufffd' not in v for v in catalog.values()))
            if code == 'hy':
                for key, value in catalog.items():
                    self.assertRegex(value, '[Ա-Ֆա-և]', key)
            if code == 'en':
                self.assertNotRegex(str(catalog), '[А-Яа-я]')
            for name in ('presentation.py', 'speech_gui.py'):
                tree = ast.parse((speech_gui.SCRIPTS / name).read_text(encoding='utf8'))
                for node in ast.walk(tree):
                    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                            and node.func.attr in ('t', 'log', 'set_status') and node.args
                            and isinstance(node.args[0], ast.Constant)):
                        self.assertIn(node.args[0].value, catalog)

    def test_windows_default(self):
        kernel = Mock()
        with patch.object(i18n.ctypes, 'windll', kernel, create=True), patch.object(i18n.os, 'name', 'nt'):
            for numeric, expected in [(0x042b, 'hy'), (0x0419, 'ru'), (0x0409, 'en'), (0x0407, 'en')]:
                kernel.kernel32.GetUserDefaultUILanguage.return_value = numeric
                self.assertEqual(i18n.windows_language(), expected)

    def test_persistence(self):
        with tempfile.TemporaryDirectory(dir=speech_gui.ROOT) as temp, \
                patch.dict(i18n.os.environ, LOCALAPPDATA=temp), \
                patch.object(i18n, 'windows_language', return_value='hy'):
            self.assertEqual(i18n.load_language(), 'hy')
            for code in i18n.LANGUAGES:
                i18n.save_language(code)
                self.assertEqual(i18n.load_language(), code)
                self.assertEqual(json.loads(i18n.settings_path().read_text()), {'language': code})
            for bad in ('{', '[]', '{"language": "xx"}', '{"language": []}'):
                i18n.settings_path().write_text(bad)
                self.assertEqual(i18n.load_language(), 'hy')

    def test_worker_translation(self):
        for key, text in i18n.CATALOGS['ru'].items():
            if key.startswith('w.'):
                line = text.format(x='test', n=3)
                found, args = i18n.worker_event(line)
                self.assertEqual(found, key)
                self.assertEqual(text.format(**args), line)
        self.assertEqual(i18n.worker_event('Аудио:     test.wav'), ('w.audio', {'x': 'test.wav'}))
        self.assertEqual(i18n.worker_event('RuntimeError: Оставьте в папке audio один исходный аудиофайл.')[0],
                         'w.only')
        self.assertEqual(i18n.worker_event('TorchCodec: log {raw}'), (None, {'text': 'TorchCodec: log {raw}'}))

    def test_progress(self):
        app = speech_gui.App.__new__(speech_gui.App)
        app.progress, app.detail = {}, Mock()
        app.worker_line('[██░░]  50.0%  00:01:00 / 00:02:00  осталось ~00:01:00')
        self.assertEqual(app.progress['value'], 50)
        self.assertIn('left', app.detail.configure.call_args.kwargs['text'])
        app.language = 'hy'
        app.show_progress()
        self.assertIn('մնացել', app.detail.configure.call_args.kwargs['text'])
