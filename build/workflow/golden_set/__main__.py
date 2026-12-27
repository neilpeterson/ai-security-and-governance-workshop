"""Build, freeze and run the golden set.

    python -m golden_set build                  pick the cases and write them for review
    python -m golden_set freeze                 fix version 1, once every case is confirmed
    python -m golden_set run                    score the development set
    python -m golden_set run --set held-out     score the held-out set: only to report, never to tune
    python -m golden_set run --repeat 3         run each case three times; it passes only if every run does

A run uses the workflow's Azure services. Two options narrow that, to show where a result comes from:

    --with model    a real model, over stand-ins for the other services
    --with rules    no Azure and no model: the baseline a model has to beat

Every command also needs the data that seed-data/generate.py writes, which holds the right answers.
"""

import argparse
import asyncio
import json
import os
import sys
from collections import Counter
from datetime import date
from pathlib import Path

import stand_ins
from exceptions_workflow import settings
from exceptions_workflow.models import Person, Role, now

from . import cases as golden
from . import pilot


DATA = Path(__file__).resolve().parents[3] / "seed-data" / "out"


def choose_parts(which: str) -> settings.Parts:
    if which == "azure":
        return settings.parts()
    return stand_ins.parts(DATA, **({"client": settings.model_client()} if which == "model" else {}))


def people() -> dict[str, Person]:
    found = json.loads((settings.HERE / "people.json").read_text(encoding="utf-8"))
    return {p["name"]: Person(name=p["name"], role=Role(p["role"]), sign_in=s) for s, p in found.items()}


async def run(args) -> int:
    version = golden.frozen()
    chosen = [c for c in golden.load() if c["set"] == args.set]
    thresholds = json.loads((golden.FOLDER / "thresholds.json").read_text(encoding="utf-8"))
    parts, started = choose_parts(args.parts), now()
    model = None if args.parts == "rules" else os.environ["FOUNDRY_MODEL"]
    used = ", ".join(f"{part}: {type(value).__name__}" for part, value in vars(parts).items())
    name = f"version {version['version']}" if version else "candidate set, not confirmed"
    print(f"{len(chosen)} {args.set} cases, {name}\n"
          f"{used}\nModel: {model or 'none (rules)'}\n")
    results = await pilot.run_all(chosen, parts, DATA, args.repeat, args.parallel)
    table = pilot.summarize(results, thresholds)
    print(pilot.report(table))

    held = args.set == golden.HELD
    if not held:
        for r in results:
            if r["outcome"] != "match" or r["violations"] or False in r["steps"].values():
                print(f"\n{r['id']} ({r['route']}): {r['outcome']}", *r["violations"], *r["reasons"], sep="\n  ")
    causes = Counter(r["reasons"][0] if r["reasons"] else "" for r in results if r["outcome"] == "error")
    for cause, count in causes.items():
        print(f"\n{count} run(s) failed: {cause}")
    seconds = sorted(r["seconds"] for r in results)
    print(f"\nMedian {seconds[len(seconds) // 2]} seconds per case.")
    if held:  # Drafts from the held-out set would give away what to tune for.
        results = [{k: v for k, v in r.items() if k not in ("draft", "reasons")} for r in results]
    path = settings.state_folder() / "pilot" / f"{started:%Y%m%d-%H%M%S}-{args.set}.json"
    pilot.save(path, {"at": started.isoformat(), "set": args.set, "model": model, "with": args.parts, "parts": used,
                      "repeat": args.repeat, "version": version and version["version"], "cases_sha256": golden.digest(),
                      "thresholds": thresholds["status"]}, table, results)
    print(f"Saved to {path}")

    met = all(r["met"] for r in table)
    if causes:
        met = False
        print("\nIncomplete: some runs failed, so these numbers don't count.")
    elif model is None:
        print("\nNo model ran. This is the baseline to beat, not evidence about a model.")
    elif not version or thresholds["status"] != "agreed" or not held or args.parts != "azure":
        print("\nNot a go or no-go: that needs a frozen version, agreed thresholds, the held-out set and every Azure service.")
    else:
        print("\nEvery threshold is met." if met else "\nNOT MET.")
    return 0 if met else 1


def main() -> int:
    parser = argparse.ArgumentParser(prog="golden_set", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("build")
    commands.add_parser("freeze").add_argument("--version", type=int, default=1)
    runner = commands.add_parser("run")
    runner.add_argument("--set", choices=[golden.DEV, golden.HELD], default=golden.DEV)
    runner.add_argument("--with", dest="parts", choices=["azure", "model", "rules"], default="azure")
    runner.add_argument("--repeat", type=int, default=1)
    runner.add_argument("--parallel", type=int, default=4)
    args = parser.parse_args()
    try:
        if args.command == "run":
            return asyncio.run(run(args))
        if args.command == "build":
            chosen = golden.build(DATA)
            golden.write(chosen)
            print(f"{len(chosen)} cases written to {golden.FOLDER}")
        else:
            print(golden.freeze(people(), date.today(), number=args.version))
    except FileNotFoundError as error:
        print(f"{error}\nGenerate the data first: run python3 seed-data/generate.py at the root of the repo.", file=sys.stderr)
        return 2
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
