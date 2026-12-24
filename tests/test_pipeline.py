"""Offline contracts. No Tk windows, model downloads or microphone access."""
import contextlib
import io
import os
from pathlib import Path
import runpy
import shutil
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import wave

from scripts import merge_transcript, speech_gui

ROOT = Path(__file__).resolve().parents[1]
DATE = '2000-01-01'


class PipelineTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.meeting = self.root / 'meetings' / DATE
        self.work = self.meeting / 'work'
        self.work.mkdir(parents=True)
        (self.meeting / 'result').mkdir()
        (self.meeting / 'audio').mkdir()
        self.audio = self.meeting / 'audio' / 'fixture.wav'
        self.audio.touch()
        (self.root / 'scripts').mkdir()

    def stage(self, index, *extra):
        script = speech_gui.STAGES[index][1]
        target = self.root / 'scripts' / script
        shutil.copyfile(ROOT / 'scripts' / script, target)
        with patch.object(sys, 'argv', [str(target), DATE, *extra]), \
                patch.dict(os.environ, {}), contextlib.redirect_stdout(io.StringIO()):
            runpy.run_path(str(target), run_name='__main__')

    @patch.object(speech_gui, 'messagebox')
    def test_prepare_and_launch(self, dialogs):
        app = speech_gui.App.__new__(speech_gui.App)
        app.meeting, app.audio, app.speakers = Mock(), Mock(), Mock()
        app.meeting.get.return_value = DATE
        app.audio.get.return_value = str(self.audio)
        app.speakers.get.return_value = '2'
        app.log, app.status, app.buttons, app.busy = Mock(), Mock(), [], False
        app.inputs, app.progress, app.detail = [], {}, Mock()
        with patch.object(speech_gui, 'MEETINGS', self.root / 'sandbox'), \
                patch.object(speech_gui, 'DIARIZE_PYTHON', Path(sys.executable)), \
                patch.object(speech_gui.threading, 'Thread') as thread:
            self.assertTrue(app.prepare())
            self.assertTrue((app.folder() / 'audio' / self.audio.name).exists())
            app.run_stage(1)
            args = thread.call_args.kwargs['args'][0]
            self.assertEqual(args, [sys.executable, '-u', str(ROOT / 'scripts' / 'diarize_full.py'), DATE, '2'])
            thread.return_value.start.assert_called_once()
            app.meeting.get.return_value = '2000-02-31'
            self.assertFalse(app.prepare())
            dialogs.showerror.assert_called_once()

    @patch.object(speech_gui, 'messagebox')
    def test_manual_names(self, dialogs):
        app = Mock()
        app.folder.return_value = self.meeting
        (self.work / 'transcript_speakers.txt').write_text(
            '[00:00:00 --> 00:00:01] SPEAKER_00: A\n'
            '[00:00:01 --> 00:00:02] SPEAKER_01: B\n', encoding='utf8')
        app.px.side_effect = lambda value: value
        app.root.winfo_screenheight.return_value = 900
        with patch.object(speech_gui, 'tk'), patch.object(speech_gui, 'scroll_area'), \
                patch.object(speech_gui, 'ttk') as ui:
            ui.Entry.return_value.get.side_effect = ['Test', 'Test', '']
            speech_gui.App.assign_names(app)
            ui.Button.call_args.kwargs['command']()
        dialogs.showerror.assert_not_called()
        named = (self.meeting / 'result' / 'transcript_named.txt').read_text(encoding='utf8')
        self.assertIn('Test: A', named)
        self.assertIn('SPEAKER_01: B', named)

    def test_pipeline(self):
        turn = SimpleNamespace(start=0, end=4, text='Test')
        model, pipeline = Mock(), Mock()
        model.return_value.transcribe.return_value = ([turn], SimpleNamespace(duration=4))
        pipeline.from_pretrained.return_value.return_value.speaker_diarization = [(turn, 'SPEAKER_00')]
        modules = {'faster_whisper': SimpleNamespace(WhisperModel=model),
                   'torch': Mock(), 'pyannote': Mock(),
                   'pyannote.audio': SimpleNamespace(Pipeline=pipeline)}
        with patch.dict(sys.modules, modules), patch.object(os, 'add_dll_directory', create=True):
            self.stage(0)
            self.stage(1, '1')
        model.assert_called_once_with('large-v3', device='cuda', compute_type='float16')
        self.assertEqual(model.return_value.transcribe.call_args.kwargs['language'], 'ru')
        pipeline.from_pretrained.assert_called_once_with('pyannote/speaker-diarization-community-1')
        self.stage(2)
        out = self.work / 'transcript_speakers.txt'
        before = out.read_bytes()
        self.assertIn('SPEAKER_00: Test', before.decode())
        self.assertTrue((self.work / 'speaker_review.txt').is_file())
        with self.assertRaises(SystemExit):
            self.stage(2)
        self.assertEqual(out.read_bytes(), before)

    def test_overlap_and_gap(self):
        segments = [(0, 3, 'A'), (1, 3, 'A'), (2, 4, 'B')]
        speaker, durations, notes = merge_transcript.analyze_speakers(0, 4, segments)
        self.assertEqual((speaker, durations), ('A', {'A': 3, 'B': 2}))
        self.assertTrue(notes)
        self.assertEqual(merge_transcript.analyze_speakers(5, 6, segments)[0], 'B')

    @patch.object(speech_gui, 'messagebox')
    def test_cleanup(self, dialogs):
        app = Mock()
        app.folder.return_value = self.meeting
        result = self.meeting / 'result'
        (result / 'transcript_named.txt').write_text(
            '[00:00:00 --> 00:00:01] A: One\n[00:00:03 --> 00:00:04] A: Two\n'
            '[00:00:07 --> 00:00:08] A: Three\n', encoding='utf8')
        speech_gui.App.clean(app)
        lines = (result / 'transcript_clean.txt').read_text(encoding='utf8').splitlines()
        self.assertEqual(len(lines), 2)
        self.assertIn('One Two', lines[0])
        speech_gui.App.clean(app)
        dialogs.showerror.assert_called_once()

    @unittest.skipUnless(os.environ.get('SPEECHBRIDGE_FFMPEG_BIN'), 'set shared FFmpeg bin')
    def test_sample(self):
        with wave.open(str(self.audio), 'wb') as stream:
            stream.setparams((1, 2, 16000, 0, 'NONE', 'NONE'))
            stream.writeframes(bytes(32000))
        (self.work / 'diarization_raw.txt').write_text(
            '[00:00:00 --> 00:00:01] SPEAKER_00\n', encoding='utf8')
        self.stage(3)
        with wave.open(str(self.work / 'speaker_samples' / 'SPEAKER_00.wav')) as sample:
            self.assertEqual((sample.getnchannels(), sample.getframerate(), sample.getnframes()),
                             (1, 16000, 16000))
        with self.assertRaises(SystemExit):
            self.stage(3)
