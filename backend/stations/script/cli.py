"""Command line interface for the script station."""

import argparse
import json
import sys
from pathlib import Path

from stations.llm import LLMError
from stations.script.generator import (
    ScriptGenerationError,
    generate_script,
    regenerate_script,
)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m stations.script")
    commands = parser.add_subparsers(dest="command", required=True)

    generate = commands.add_parser("generate", help="create a new story script")
    generate.add_argument("--genre", required=True)
    generate.add_argument("--idea", required=True)
    generate.add_argument("--summary")
    generate.add_argument("--provider", choices=("gemini", "groq"), default="gemini")

    approve = commands.add_parser("approve", help="approve a script")
    approve.add_argument("project_folder", type=Path)

    regenerate = commands.add_parser("regenerate", help="make a new script version")
    regenerate.add_argument("project_folder", type=Path)
    regenerate.add_argument("--provider", choices=("gemini", "groq"), default="gemini")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "generate":
            folder, script = generate_script(args.genre, args.idea, args.summary, args.provider)
            print(f"Created {folder / 'script.json'} (status: {script['status']})")
        elif args.command == "approve":
            path = args.project_folder / "script.json"
            script = json.loads(path.read_text(encoding="utf-8"))
            script["status"] = "script_approved"
            path.write_text(json.dumps(script, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"Approved {path}")
        else:
            script = regenerate_script(args.project_folder, args.provider)
            print(f"Regenerated {args.project_folder / 'script.json'} (provider: {script['provider']})")
    except (LLMError, ScriptGenerationError, OSError, json.JSONDecodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
