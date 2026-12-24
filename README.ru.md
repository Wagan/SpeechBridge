# SpeechBridge

[Հայերեն](README.hy.md) · [English](README.md) · [Русский](README.ru.md)

SpeechBridge — настольное приложение для локальной расшифровки записей совещаний в Windows. Whisper формирует текст с таймкодами, pyannote разделяет голоса. Пользователь слушает короткие образцы и сам присваивает имена. Перед передачей стенограммы сверяйте спорные реплики с записью.

**В v0.1.1 доступны армянский, английский и русский интерфейсы.** Выберите язык на верхней панели без перезапуска. При первом запуске используется поддерживаемый язык интерфейса Windows, иначе английский. Выбор сохраняется в `%LOCALAPPDATA%\SpeechBridge\ui.json`. Распознавание остаётся русскоязычным. Смена языка сохраняет метки говорящих, имена файлов и текст стенограммы. Установщика пока нет.

![Главное окно SpeechBridge на русском языке](docs/screenshots/speechbridge-ru.png)

## Запуск из исходников

Нужны 64-разрядный Python 3.12 с Tk, видеокарта NVIDIA с совместимым драйвером и сборка FFmpeg shared с DLL. Создайте два окружения в корне проекта. Списки зависимостей отражают исходную систему. Установка с нуля не проверялась. В командах PowerShell замените пример пути к FFmpeg своим.

**Ограничение установки.** В проверенном [индексе CUDA 13.0](https://download.pytorch.org/whl/cu130/torch/) не найдена сборка torch 2.14.1+cu130 для Windows CPython 3.12. Команды ниже требуют соответствующих пакетов. Если окружения уже готовы, укажите их абсолютные пути в SPEECHBRIDGE_WHISPER_ENV и SPEECHBRIDGE_DIARIZE_ENV и пропустите создание окружений и установку. Для [входа в Hub](https://huggingface.co/docs/huggingface_hub/guides/cli) используйте имеющееся окружение диаризации.

```powershell
py -3.12 -m venv whisper-env
py -3.12 -m venv diarize-env
.\whisper-env\Scripts\python.exe -m pip install -r requirements/whisper.txt
.\diarize-env\Scripts\python.exe -m pip install -r requirements/diarize.txt --extra-index-url https://download.pytorch.org/whl/cu130
$env:SPEECHBRIDGE_FFMPEG_BIN = 'C:\ffmpeg\shared\bin'
.\diarize-env\Scripts\hf.exe auth login
.\start_speech.bat
```

До команды входа примите [условия доступа к Community-1](https://huggingface.co/pyannote/speaker-diarization-community-1). Вводите токен чтения только по запросу в терминале. Для первой загрузки моделей нужна сеть. Локальная обработка не гарантирует полностью автономную работу.

1. Укажите свободную дату, число говорящих и один файл WAV, FLAC, MP3, M4A или MP4. Подготовьте папку совещания.
2. Выполните этапы 1–4 по порядку. Проверьте `work/speaker_review.txt` и прослушайте образцы из `work/speaker_samples`.
3. На этапе 5 присвойте имена, на этапе 6 объедините реплики. Откройте `meetings/YYYY-MM-DD/result/transcript_clean.txt`.

Вся папка совещания конфиденциальна, включая копию исходного файла. Существующие результаты могут блокировать повторный запуск. Перед исправлениями сделайте резервную копию.

Собственный код SpeechBridge распространяется по [Apache License 2.0](LICENSE). Для сторонних компонентов и моделей действуют их собственные условия. Установка с нуля и полный цикл обработки на GPU не проверены.

[Сторонние лицензии](docs/THIRD_PARTY.md) · [План развития](docs/ROADMAP.md)

Copyright 2026 Magnetoring LLC (Armenia).

Автор проекта — Vagan Sarukhanov · [vagan@magnetoring.am](mailto:vagan@magnetoring.am) · [GitHub](https://github.com/Wagan/SpeechBridge)
