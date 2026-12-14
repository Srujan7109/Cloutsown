import asyncio
from pathlib import Path


EDGE_TIMEOUT_SECONDS = 30


async def _save(text: str, voice: str, output_path: Path) -> None:
    try:
        import edge_tts
    except ImportError as exc:
        raise RuntimeError(
            "Edge TTS is unavailable. Install backend requirements with "
            "python -m pip install -r requirements.txt."
        ) from exc
    await edge_tts.Communicate(text, voice).save(str(output_path))


def synthesize(text: str, voice: str, speed: float, output_path: Path) -> None:
    """Save Edge TTS audio with a bounded network wait."""
    rate = round((speed - 1.0) * 100)
    async def save_with_rate() -> None:
        try:
            import edge_tts
        except ImportError as exc:
            raise RuntimeError(
                "Edge TTS is unavailable. Install backend requirements with "
                "python -m pip install -r requirements.txt."
            ) from exc
        await asyncio.wait_for(
            edge_tts.Communicate(text, voice, rate=f"{rate:+d}%").save(
                str(output_path)
            ),
            timeout=EDGE_TIMEOUT_SECONDS,
        )

    try:
        asyncio.run(save_with_rate())
    except TimeoutError as exc:
        raise RuntimeError(
            f"Edge TTS timed out after {EDGE_TIMEOUT_SECONDS} seconds. Check your connection and try again."
        ) from exc
    except Exception as exc:
        raise RuntimeError(f"Edge TTS request failed: {exc}") from exc


async def english_voices() -> list[str]:
    """Return the service's current English voice names."""
    try:
        import edge_tts

        voices = await asyncio.wait_for(
            edge_tts.list_voices(), timeout=EDGE_TIMEOUT_SECONDS
        )
    except TimeoutError as exc:
        raise RuntimeError(
            f"Edge TTS voice lookup timed out after {EDGE_TIMEOUT_SECONDS} seconds. Check your connection and try again."
        ) from exc
    except Exception as exc:
        raise RuntimeError(f"Edge TTS could not list voices: {exc}") from exc
    return [item["ShortName"] for item in voices if item["Locale"].startswith("en-")]
