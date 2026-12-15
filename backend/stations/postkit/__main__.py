"""Command line tools for preparing and tracking an owner-posted reel."""

import argparse
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from .core import prepare_kit, read_post, read_results, write_post, write_results


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m stations.postkit")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("prepare", "show"):
        command = commands.add_parser(name)
        command.add_argument("folder", type=Path)
    mark = commands.add_parser("mark")
    mark.add_argument("folder", type=Path)
    mark.add_argument("--state", choices=("scheduled", "posted", "skipped"), required=True)
    mark.add_argument("--url")
    mark.add_argument("--at")
    result = commands.add_parser("result")
    result.add_argument("folder", type=Path)
    result.add_argument("--label", required=True)
    for field in ("views", "likes", "comments", "shares", "saves", "follows"):
        result.add_argument(f"--{field}", type=int, required=field in {"views", "likes", "comments", "shares", "saves"})
    result.add_argument("--avg-watch-sec", type=float)
    args = parser.parse_args()
    folder = args.folder.expanduser().resolve()
    if not folder.is_dir():
        parser.error(f"project folder does not exist: {folder}")
    if args.command == "prepare":
        post, errors = prepare_kit(folder)
        print(json.dumps({"post": post, "preflight_errors": errors}, ensure_ascii=False, indent=2))
    elif args.command == "show":
        print(json.dumps({"post": read_post(folder), "results": read_results(folder)}, ensure_ascii=False, indent=2))
    elif args.command == "mark":
        post = read_post(folder)
        post["state"] = {"scheduled": "scheduled_in_instagram", "posted": "posted", "skipped": "skipped"}[args.state]
        if args.url is not None: post["instagram_url"] = args.url
        if args.at:
            parsed = datetime.strptime(args.at, "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo("Asia/Kolkata"))
            if args.state == "scheduled": post["instagram_scheduled_at"] = parsed.isoformat()
            if args.state == "posted": post["posted_at"] = parsed.isoformat()
        write_post(folder, post)
        script_path = folder / "script.json"
        script = json.loads(script_path.read_text(encoding="utf-8"))
        if args.state in ("scheduled", "posted"):
            script["status"] = args.state
            script_path.write_text(json.dumps(script, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(post, ensure_ascii=False, indent=2))
    else:
        results = read_results(folder)
        entry = {"logged_at": datetime.now(ZoneInfo("Asia/Kolkata")).isoformat(), "label": args.label}
        for field in ("views", "likes", "comments", "shares", "saves", "avg_watch_sec", "follows"):
            value = getattr(args, field)
            if value is not None: entry[field] = value
        results.append(entry)
        write_results(folder, results)
        print(json.dumps(entry, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
