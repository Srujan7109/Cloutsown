# Step 3: Captions station

## 1. What was built

A local command line station that listens to a project's voice MP3 and saves each spoken word with start and end times. The video station can later group those words into screen captions.

## 2. How it works, step by step

1. The command checks that `script.json` says `voice_done` and that `voice.mp3` exists. `--force` skips the status check for testing.
2. It loads the configured Whisper model. The first run may download it; a short message appears while it starts.
3. It sends the narration text to the model as a prompt to help with names and unusual words.
4. It checks every word and timestamp, fixes tiny overlaps, and rejects larger overlaps or a last word too far from the audio length.
5. It writes `captions.json` and changes the script status to `captions_done`.

## 3. Files created and what each is for

- `backend/stations/captions/`: transcription, validation, run logic, and command line.
- `backend/config/captions.json`: model, device, number format, and language settings.
- `backend/tests/test_captions.py`: checks validation and station behavior using a mocked transcriber.
- `backend/requirements.txt`: pinned faster-whisper package.
- Each project gets `captions.json` with the word list, model, device, audio length, and creation time.
- `docs/step-03-captions-station.md`: this guide.

## 4. How to run it

From `backend/`, install the packages and run:

```powershell
python -m pip install -r requirements.txt
python -m stations.captions run ..\projects\YOUR-PROJECT
python -m stations.captions run ..\projects\YOUR-PROJECT --model small.en --device cpu
python -m stations.captions show ..\projects\YOUR-PROJECT
```

The default model is `small.en` on CPU. Set `device` to `cuda` in the config or use `--device cuda` only if your optional CUDA setup is ready. A CUDA error stops with a message suggesting CPU; the station does not switch devices on its own.

## 5. How to test it

From `backend/`, run `python -m pytest`. The tests use a fake transcriber and do not load a model or process audio.

## 6. What was not done or is uncertain

No video captions or on-screen line grouping are made here; the video station will handle that. The first real run downloads the selected model. CUDA support is optional and is not installed or configured by this station.

## 7. Decisions and why

The small English model is the default for English narration. The CPU default uses the `int8` compute type. Word timing is checked against `voice.json`; if that file is missing, `ffprobe` measures the MP3 length.

To check that captions are in sync, use `show` to read the first 30 words and their start and end times. Play `voice.mp3` alongside the table and check that the times follow each spoken word. The final word should end close to the measured audio length.
