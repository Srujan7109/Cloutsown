import argparse
import json
import sys
from pathlib import Path

from .runner import CaptionsError, run_captions


BACKEND_DIR = Path(__file__).resolve().parents[2]
CONFIG_PATH = BACKEND_DIR / "config" / "captions.json"


def _show(project: Path) -> None:
    path = project / "captions.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CaptionsError(f"Could not read {path}: {exc}") from exc
    words = data.get("words") if isinstance(data, dict) else None
    if not isinstance(words, list) or not words:
        raise CaptionsError("captions.json has no words to show.")
    print(f"{'#':>3}  {'START':>8}  {'END':>8}  WORD")
    print("-" * 52)
    for index, word in enumerate(words[:30], start=1):
        print(f"{index:>3}  {word['start']:>8.2f}  {word['end']:>8.2f}  {word['word']}")
    print(f"\nTotal words: {len(words)}")
    print(f"Last word ends: {words[-1]['end']:.2f}s")


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m stations.captions")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="Create word-timed captions for a voice project")
    run.add_argument("project_folder", type=Path)
    run.add_argument("--model")
    run.add_argument("--device", choices=["cpu", "cuda"])
    run.add_argument("--force", action="store_true")
    show = commands.add_parser("show", help="Print a caption timing preview")
    show.add_argument("project_folder", type=Path)
    args = parser.parse_args()
    project = args.project_folder if args.project_folder.is_absolute() else (Path.cwd() / args.project_folder).resolve()
    try:
        if args.command == "run":
            output, count, end = run_captions(project, CONFIG_PATH, args.model, args.device, args.force)
            print(f"Created {output} ({count} words; last word ends at {end:.2f}s).")
        else:
            _show(project)
    except CaptionsError as exc:
        print(f"Captions station error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
