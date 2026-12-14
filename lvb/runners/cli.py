"""Run one model over a set of clips and write its predictions CSV.

    lvb-run --model whisper-large-v3 --manifest clips.csv --out predictions/whisper-large-v3.csv [--g2p]
    lvb-run --list

The manifest is a CSV with columns: clip_id, language, audio_path, and
intended_word (needed only for pronunciation checkers, which are told the word).
Next to the predictions it writes <model>.run.json: the model identifier and
version, the run date and the lvb version, which lvb-report lists.
In the real benchmark this runs at the independent custodian, next to the
private audio. The predictions file holds per-clip answers, so it stays with
the custodian too; only aggregate scores are published.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path

from lvb import __version__
from lvb.data import LANGUAGES, MODEL_CALLS, PREDICTION_COLUMNS
from lvb.ipa import split_ipa
from lvb.runners import RUNNERS, Checker, create_runner, get_runner_class


def read_manifest(path: Path, need_word: bool = False) -> list[dict[str, str]]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = [{k: (v or "").strip() for k, v in row.items() if k is not None} for row in csv.DictReader(f)]
    for i, row in enumerate(rows, start=2):
        if row.get("language") not in LANGUAGES:
            raise ValueError(f"{path}:{i}: language must be one of {LANGUAGES}")
        if not row.get("clip_id") or not row.get("audio_path"):
            raise ValueError(f"{path}:{i}: clip_id and audio_path are required")
        if need_word and not row.get("intended_word"):
            raise ValueError(f"{path}:{i}: intended_word is required for a pronunciation checker")
    return rows


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="lvb-run", description=__doc__.split("\n\n")[0])
    parser.add_argument("--model", choices=sorted(RUNNERS))
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--g2p", action="store_true",
                        help="for word models: also convert the text to phones with a G2P tool (an optional "
                             "Track 3 baseline that does not measure hearing; see METHODOLOGY.md 4.3)")
    parser.add_argument("--device", help="cuda or cpu (default: cuda if available)")
    parser.add_argument("--list", action="store_true", help="list available models and exit")
    args = parser.parse_args(argv)

    if args.list:
        for name, (_, _, description) in RUNNERS.items():
            print(f"{name:24} {description}")
        return 0
    if not (args.model and args.manifest and args.out):
        parser.error("--model, --manifest and --out are required")

    checker = issubclass(get_runner_class(args.model), Checker)
    try:
        manifest = read_manifest(args.manifest, need_word=checker)
    except (ValueError, FileNotFoundError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    overrides = {"device": args.device} if args.device else {}
    runner = create_runner(args.model, **overrides)
    g2p = None
    if args.g2p and runner.output == "text":
        from lvb.runners.g2p import G2P

        g2p = G2P()
    elif args.g2p:
        print("warning: --g2p applies only to models that write words; ignored", file=sys.stderr)

    base = args.manifest.parent
    args.out.parent.mkdir(parents=True, exist_ok=True)
    started = time.time()
    started_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with open(args.out, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=PREDICTION_COLUMNS, lineterminator="\n")
        writer.writeheader()
        for i, row in enumerate(manifest, start=1):
            out = {c: "" for c in PREDICTION_COLUMNS}
            out["clip_id"] = row["clip_id"]
            language = row["language"]
            audio = base / row["audio_path"]
            if not runner.supports(language):
                out["status"] = "unsupported"
            elif runner.output == "call":
                out["status"] = "ok"
                call = runner.judge(audio, language, row["intended_word"])
                if call not in MODEL_CALLS:
                    raise ValueError(f"{args.model} returned {call!r} for {row['clip_id']}; expected {MODEL_CALLS}")
                out["call"] = call
            elif runner.output == "phones":
                out["status"] = "ok"
                out["phones"] = " ".join(split_ipa(runner.transcribe(audio, language), language))
                out["phones_source"] = "model" if out["phones"] else ""
            else:
                out["status"] = "ok"
                answer = runner.transcribe(audio, language)
                out["text"] = answer
                ipa = g2p.ipa(answer, language) if g2p else None
                if ipa:
                    out["phones"] = " ".join(split_ipa(ipa, language))
                    out["phones_source"] = "g2p_baseline"
                elif g2p and answer.strip():
                    print(f"warning: G2P could not convert the text for {row['clip_id']}", file=sys.stderr)
            writer.writerow(out)
            print(f"[{i}/{len(manifest)}] {row['clip_id']}", file=sys.stderr)
    # Record which model version ran, and when, next to its answers.
    run_info = {
        "model": args.model,
        "model_id": runner.model_id,
        "run_started_utc": started_utc,
        "clips": len(manifest),
        "g2p_baseline": g2p is not None,
        "lvb_version": __version__,
    }
    run_path = args.out.with_suffix(".run.json")
    run_path.write_text(json.dumps(run_info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {args.out} and {run_path.name} ({runner.model_id}, {len(manifest)} clips, "
          f"{time.time() - started:.0f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
