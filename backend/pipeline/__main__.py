"""Command line interface for the pipeline controller."""

import argparse
import sys

from .controller import PipelineError, all_projects, create_and_run, next_step, project_status, run_pipeline


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m pipeline")
    commands = parser.add_subparsers(dest="command", required=True)
    new = commands.add_parser("new")
    new.add_argument("--genre", required=True)
    new.add_argument("--idea", required=True)
    new.add_argument("--summary")
    new.add_argument("--provider", choices=("gemini", "groq"), default="gemini")
    for name in ("next", "run"):
        command = commands.add_parser(name)
        command.add_argument("project_folder")
    status = commands.add_parser("status")
    status.add_argument("project_folder", nargs="?")
    args = parser.parse_args(argv)
    try:
        if args.command == "new":
            folder, state = create_and_run(args.genre, args.idea, args.summary, args.provider)
            print(f"Project: {folder} (status: {state})")
        elif args.command == "next":
            next_step(args.project_folder)
        elif args.command == "run":
            run_pipeline(args.project_folder)
        elif args.project_folder:
            result = project_status(args.project_folder)
            print(f"Project: {result['project']}\nStatus: {result['status']}\nFiles: {', '.join(result['files'])}\nNext action: {result['next_action']}")
        else:
            print("NAME\tSTATUS\tCREATED\tFINAL.MP4")
            for name, state, created, final in all_projects():
                print(f"{name}\t{state}\t{created}\t{'yes' if final else 'no'}")
    except (PipelineError, OSError, ValueError, RuntimeError) as exc:
        print(f"Pipeline error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
