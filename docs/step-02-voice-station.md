# Step 2: Voice station

## 1. What was built

A command line station that turns the approved story narration into an MP3. It supports local Kokoro speech and online Edge speech, with an automatic Kokoro-to-Edge fallback option.

## 2. How it works, step by step

1. The command reads `script.json` and checks that its status is `script_approved`. The `--force` option skips that check for testing.
2. It tidies spaces and changes common story abbreviations into spoken forms.
3. Kokoro or Edge creates audio. FFmpeg writes the MP3, and ffprobe measures its actual length. Audio longer than 90 seconds gets a warning.
4. The station writes `voice.mp3` and `voice.json`, then changes the script status to `voice_done`.

## 3. Files created and what each is for

- `backend/stations/voice/`: text preparation, Kokoro and Edge engines, runner, and command line.
- `backend/config/voice.json`: the stories account's engine, voice, and speed.
- `backend/config/pronunciations.json`: written terms and the way they should be spoken.
- `backend/tests/test_voice.py`: checks without real speech generation.
- `backend/requirements.txt`: pinned TTS packages and the CPU version of PyTorch.
- `backend/assets/voice_samples/`: listening samples created by the `samples` command.
- `docs/step-02-voice-station.md`: this guide.

## 4. How to run it

Use Python 3.11 or 3.12. Kokoro 0.9.4 does not support Python 3.13. From `backend/`, install Python packages and make sure FFmpeg is on PATH:

```powershell
python -m pip install -r requirements.txt
python -m stations.voice run ..\projects\YOUR-PROJECT
python -m stations.voice run ..\projects\YOUR-PROJECT --engine auto
python -m stations.voice samples --engine kokoro
python -m stations.voice samples --engine edge
```

The default account engine is Kokoro. Edge needs an internet connection and chooses an available English voice when one is not specified. The station reports where it saved the files and prints the measured duration.

On Windows, install eSpeak NG for Kokoro by opening the official [eSpeak NG releases](https://github.com/espeak-ng/espeak-ng/releases), downloading the latest x64 `.msi`, and running that installer. Install FFmpeg with `winget install Gyan.FFmpeg`, then reopen the terminal so `ffmpeg` and `ffprobe` are available on PATH.

## 5. How to test it

From `backend/`, run `python -m pytest`. Tests mock speech engines and audio measurement; they do not make TTS requests.

## 6. What was not done or is uncertain

The samples and project audio still need to be generated on a machine with FFmpeg and ffprobe installed. Kokoro also needs eSpeak NG on Windows. Edge needs internet access and relies on Microsoft's online speech service being available.

## 7. Decisions and why

Kokoro is the default because it runs locally. Edge is the fallback when `--engine auto` is selected. The speed setting uses `1.0` for normal speed. Real duration comes from ffprobe, and a long narration is flagged instead of silently shortened.

To choose a voice, run `samples` once for each engine and listen to the MP3s in `assets/voice_samples/`. Pick the voice you prefer and set its exact name in `backend/config/voice.json`; an Edge voice name can also be supplied with `--voice`.
