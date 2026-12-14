from pathlib import Path


def synthesize(text: str, voice: str, speed: float, wav_path: Path) -> None:
    """Write Kokoro's generated English audio to a temporary WAV file."""
    try:
        import soundfile as sf
        from kokoro import KPipeline
    except ImportError as exc:
        raise RuntimeError(
            "Kokoro is unavailable. Install backend requirements with "
            "python -m pip install -r requirements.txt."
        ) from exc

    language = voice[0] if voice and voice[0] in "ab" else "a"
    pipeline = KPipeline(lang_code=language)
    chunks = [audio for _, _, audio in pipeline(text, voice=voice, speed=speed)]
    if not chunks:
        raise RuntimeError("Kokoro returned no audio.")
    import numpy as np

    arrays = [
        audio.detach().cpu().numpy() if hasattr(audio, "detach") else np.asarray(audio)
        for audio in chunks
    ]
    sf.write(wav_path, np.concatenate(arrays), 24000)
