from pathlib import Path


class TranscriptionError(RuntimeError):
    """The model could not load or transcribe audio."""


def transcribe_audio(
    audio_path: Path,
    narration: str,
    model_name: str,
    device: str,
    compute_type: str,
    language: str,
) -> list[dict]:
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise TranscriptionError("faster-whisper is not installed. Install backend/requirements.txt.") from exc

    try:
        model = WhisperModel(model_name, device=device, compute_type=compute_type)
    except Exception as exc:
        message = f"Could not load model {model_name!r} on device {device!r}: {exc}"
        if device == "cuda":
            message += ". Check your optional CUDA setup or retry with --device cpu. The station will not switch devices automatically."
        raise TranscriptionError(message) from exc

    try:
        segments, _info = model.transcribe(
            str(audio_path),
            language=language,
            word_timestamps=True,
            initial_prompt=narration,
        )
        words = []
        for segment in segments:
            for word in segment.words or []:
                words.append({"word": word.word, "start": word.start, "end": word.end})
        return words
    except Exception as exc:
        message = f"Transcription failed on device {device!r}: {exc}"
        if device == "cuda":
            message += ". Check your optional CUDA setup or retry with --device cpu. The station will not switch devices automatically."
        raise TranscriptionError(message) from exc
