"""Build the results table: model x track, overall and by language and age group.

    lvb-report                                   # scores the synthetic sample data
    lvb-report --labels L.csv --predictions DIR --out results/my_results.md

Writes a Markdown report, and a CSV with one row per model / slice / metric:
the value, its 95% interval, the number of clips, and a note (Track 2 calls
derived from a model's words or sounds, and synthetic data).
"""

from __future__ import annotations

import argparse
import csv
import math
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from lvb import __version__
from lvb.agreement import TherapistAgreement, therapist_agreement
from lvb.data import (
    AGE_GROUPS,
    LANGUAGE_NAMES,
    LANGUAGES,
    Clip,
    DataError,
    Prediction,
    answer_kinds,
    load_labels,
    load_predictions,
    load_run_info,
)
from lvb.scorers import ErrorDetectionResult, PhoneticResult, Proportion
from lvb.scorers import score_error_detection, score_phonetic, score_recognition

DEFAULT_LABELS = Path("data/sample/labels.csv")
DEFAULT_PREDICTIONS = Path("data/sample/predictions")
DEFAULT_OUT = Path("results/sample_results.md")

SYNTHETIC_PREFIX = "syn-"


@dataclass(frozen=True)
class SliceResult:
    model: str
    slice_kind: str  # "overall" | "language" | "age_group"
    slice_value: str
    attempted: int  # clips in this group with a spoken attempt
    n: int  # of those, clips in a language the model supports
    recognition: Proportion | None  # None = model did not enter the track
    error_detection: ErrorDetectionResult | None
    phonetic: PhoneticResult | None


def _slices(clips: Sequence[Clip]) -> list[tuple[str, str, list[Clip]]]:
    out = [("overall", "All", list(clips))]
    for lang in LANGUAGES:
        subset = [c for c in clips if c.language == lang]
        if subset:
            out.append(("language", lang, subset))
    for age in AGE_GROUPS:
        subset = [c for c in clips if c.age_group == age]
        if subset:
            out.append(("age_group", age, subset))
    return out


def is_synthetic(clips: Sequence[Clip]) -> bool:
    """True if every clip is made up. Mixing made-up and real clips is refused."""
    flags = {c.clip_id.startswith(SYNTHETIC_PREFIX) for c in clips}
    if flags == {True, False}:
        raise DataError(f"labels mix synthetic ('{SYNTHETIC_PREFIX}...') and real clips; score them separately")
    return flags == {True}


def missing_answers(clips: Sequence[Clip], predictions: dict[str, dict[str, Prediction]]) -> dict[str, int]:
    """Clips with a spoken attempt that a model has no row for. They count as wrong."""
    counts = {model: sum(c.attempted and c.clip_id not in preds for c in clips) for model, preds in predictions.items()}
    return {model: count for model, count in sorted(counts.items()) if count}


def evaluate(
    clips: Sequence[Clip],
    predictions: dict[str, dict[str, Prediction]],
    n_resamples: int = 1000,
    seed: int = 0,
) -> list[SliceResult]:
    known = {c.clip_id for c in clips}
    for model, preds in predictions.items():
        unknown = sorted(set(preds) - known)
        if unknown:
            raise DataError(f"{model}: predictions for clip(s) not in labels: {', '.join(unknown[:5])}")

    results = []
    for model in sorted(predictions):
        preds = predictions[model]
        # Which tracks a model enters is decided once, over all its answers, not per group.
        kinds = answer_kinds(preds.values())
        for kind, value, subset in _slices(clips):
            pairs = [(c, preds.get(c.clip_id)) for c in subset]
            results.append(
                SliceResult(
                    model=model,
                    slice_kind=kind,
                    slice_value=value,
                    attempted=sum(c.attempted for c in subset),
                    n=sum(c.attempted and (p is None or p.supported) for c, p in pairs),
                    recognition=score_recognition(pairs, kinds=kinds),
                    error_detection=score_error_detection(pairs, n_resamples=n_resamples, seed=seed, kinds=kinds),
                    phonetic=score_phonetic(pairs, n_resamples=n_resamples, seed=seed, kinds=kinds),
                )
            )
    return results


# ---------------------------------------------------------------- formatting


def _pct(x: float) -> str:
    return "–" if math.isnan(x) else f"{x * 100:.0f}"


def _fmt_prop(p: Proportion | None) -> str:
    if p is None or p.n == 0:
        return "n/a"
    lo, hi = p.ci
    return f"{_pct(p.value)}% [{_pct(lo)}, {_pct(hi)}]"


def _fmt_rate(value: float, ci: tuple[float, float]) -> str:
    if math.isnan(value):
        return "n/a"
    lo, hi = ci
    return f"{_pct(value)}% [{_pct(lo)}, {_pct(hi)}]"


def _fmt_kappa(k: float, ci: tuple[float, float]) -> str:
    if math.isnan(k):
        return "n/a"
    lo, hi = ci
    lo_s = "–" if math.isnan(lo) else f"{lo:.2f}"
    hi_s = "–" if math.isnan(hi) else f"{hi:.2f}"
    return f"{k:.2f} [{lo_s}, {hi_s}]"


def _fmt_per(r: PhoneticResult | None) -> str:
    if r is None or r.n == 0:
        return "n/a"
    tag = " (G2P baseline)" if r.baseline else ""
    return _fmt_rate(r.value, r.ci) + tag


# Marks a Track 2 call worked out from a model's output rather than made by the model.
CALL_MARKS = {"own": "", "words": " †", "sounds": " ‡"}
CALL_NOTES = {"own": "", "words": "calls derived from words", "sounds": "calls derived from sounds"}


def _model_label(r: SliceResult) -> str:
    return r.model + (CALL_MARKS[r.error_detection.source] if r.error_detection is not None else "")


HEADER = (
    "| {first}Model | Clips | Track 1: recognised ↑ | Track 2: errors caught ↑ "
    "| Track 2: false alarms ↓ | Track 2: agreement κ ↑ | Track 3: sound error rate ↓ |"
)


def _table(rows: list[SliceResult], first_col: str | None, first_value) -> list[str]:
    lines = [HEADER.format(first=f"{first_col} | " if first_col else "")]
    lines.append("|" + "---|" * (7 + (1 if first_col else 0)))
    for r in rows:
        prefix = f"| {first_value(r)} " if first_col else ""
        if r.n == 0:
            cells = ["0", "n/a", "n/a", "n/a", "n/a", "n/a"]
            label = f"{r.model} (language not supported)" if r.attempted else r.model
        else:
            ed = r.error_detection
            cells = [
                str(r.n),
                _fmt_prop(r.recognition),
                _fmt_prop(ed.caught) if ed else "n/a",
                _fmt_prop(ed.false_alarms) if ed else "n/a",
                _fmt_kappa(ed.kappa, ed.kappa_ci) if ed else "n/a",
                _fmt_per(r.phonetic),
            ]
            label = _model_label(r)
        lines.append(f"{prefix}| {label} | " + " | ".join(cells) + " |")
    return lines


def render_markdown(
    clips: Sequence[Clip],
    results: list[SliceResult],
    agreement: TherapistAgreement,
    labels_path: Path,
    n_resamples: int,
    seed: int,
    predictions_path: Path | None = None,
    runs: dict[str, dict] | None = None,
) -> str:
    attempted = sum(c.attempted for c in clips)
    models = sorted({r.model for r in results})
    out: list[str] = ["# Little Voices Benchmark: results", ""]
    if is_synthetic(clips):
        out += [
            "> **⚠️ SYNTHETIC DATA: NOT REAL RESULTS.** Every clip and every model answer here is made up.",
            "> These numbers say nothing about how any real model performs. They only show how the",
            "> scoring works and what the published table will look like. The models are invented",
            "> too, not real products (the sample's models are described in DATA.md).",
            "",
        ]
    out += [
        f"Labels: `{labels_path.as_posix()}`: {len(clips)} clips, {attempted} with a spoken attempt "
        f"({len(clips) - attempted} 'no response' clips are excluded from every track).",
    ]
    if predictions_path is not None:
        out.append(f"Predictions: `{predictions_path.as_posix()}`: {len(models)} models.")
    out += [
        f"Numbers in brackets are 95% intervals (Wilson for percentages; bootstrap with "
        f"{n_resamples} resamples and seed {seed} for κ and the sound error rates).",
        f"Generated by `lvb-report` v{__version__}.",
        "",
        "## Therapist agreement: the human reference",
        "",
        "Two therapists labelled every clip independently. Where they disagreed on the judgement or on the",
        "sounds, a third therapist decided, and the models are scored against those final labels.",
        "A model that agrees with the final labels about as well as the two therapists agree with each other",
        "is working at about a therapist's level.",
        "",
        "| Measure | Value |",
        "|---|---|",
        f"| Clips labelled by both therapists | {agreement.raw.n} |",
        f"| Same judgement (correct / close / error / no response) | {_fmt_prop(agreement.raw)} |",
        f"| Cohen's κ, 4-way judgement | "
        f"{_fmt_kappa(agreement.kappa_judgement, agreement.kappa_judgement_ci)} |",
        f"| Cohen's κ, error vs correct (compare with Track 2 κ) | "
        f"{_fmt_kappa(agreement.kappa_error, agreement.kappa_error_ci)} |",
        f"| Sound error rate between the two transcriptions (compare with Track 3) | "
        f"{_fmt_rate(agreement.sound_error_rate, agreement.sound_error_rate_ci)} |",
        f"| Clips sent to a third therapist | {agreement.adjudicated} |",
        "",
    ]
    out += ["## Overall", ""]
    out += _table([r for r in results if r.slice_kind == "overall"], None, None)
    out += ["", "## By language", ""]
    by_lang = sorted(
        (r for r in results if r.slice_kind == "language"),
        key=lambda r: (LANGUAGES.index(r.slice_value), r.model),
    )
    out += _table(by_lang, "Language", lambda r: LANGUAGE_NAMES[r.slice_value])
    out += ["", "## By age group", ""]
    by_age = sorted(
        (r for r in results if r.slice_kind == "age_group"),
        key=lambda r: (AGE_GROUPS.index(r.slice_value), r.model),
    )
    out += _table(by_age, "Age (years)", lambda r: r.slice_value)
    out += [
        "",
        "## How to read this",
        "",
        "- **Clips.** Clips with a spoken attempt in a language the model supports. A model's overall "
        "scores cover only those languages, so compare models with different language support on the "
        "language rows.",
        "- **Track 1: recognised.** % of clips where the model wrote the word the child *meant* "
        '("wabbit" → "rabbit" is a pass). Higher is better.',
        "- **Track 2: errors caught.** Of the clips therapists marked as an error or close attempt, "
        "the % the model flagged. Higher is better.",
        "- **Track 2: false alarms.** Of the clips therapists marked correct, the % the model wrongly "
        "flagged. Lower is better. A model that flags everything catches every error, but also raises "
        "100% false alarms and gets κ = 0.",
        "- **Track 2: agreement κ.** Cohen's kappa between the model's calls and the therapists' final "
        "judgements: 1 = perfect, 0 = no better than chance. Compare it with the therapists' "
        "error-vs-correct κ above.",
        "- **Track 3: sound error rate.** Phone Error Rate against the therapists' transcription. "
        "Lower is better. Compare it with the therapists' own sound error rate above.",
    ]
    sources = {r.error_detection.source for r in results if r.error_detection is not None}
    if "words" in sources:
        out.append(
            "- **†** Track 2 call *derived* from the model's words: \"mispronounced\" whenever its text does "
            "not contain the intended word. For such a model, each mispronounced word counts for Track 1 or "
            "for Track 2, never both."
        )
    if "sounds" in sources:
        out.append(
            "- **‡** Track 2 call *derived* from the sounds the model wrote: \"mispronounced\" whenever they "
            "match none of the adult pronunciations the therapists wrote for the word. This is strict: one "
            "misheard sound in a correctly said word is a false alarm."
        )
    if "own" in sources:
        out.append(
            "- A model with Track 2 scores and no mark makes its own call. A pronunciation checker is one: "
            "it is told the intended word, so it does not enter Track 1."
        )
    if any(r.phonetic is not None and r.phonetic.baseline for r in results):
        out.append(
            "- **(G2P baseline)** This model only writes words. Its words were converted to sounds by a "
            "separate tool, so the number shows how much of the child's actual sounds survive in its "
            "words, not what it heard. Do not compare it with phone recognisers."
        )
    out += [
        "- **n/a** The model does not support that language, does not give that kind of answer "
        "(for example, a phone recogniser on Track 1), or the group has nothing to measure "
        "(for example, no correctly said words, so no false-alarm rate).",
        "- A missing answer counts as wrong.",
        "- Small groups give wide intervals. Overlapping intervals mean the difference may be chance. "
        "When every clip in a small group agrees, a bootstrap interval can shrink to a single value "
        "(such as [1.00, 1.00]); that means too few clips, not certainty.",
        "",
    ]
    if runs:
        out += [
            "## Model runs",
            "",
            "Recorded by `lvb-run` next to each model's answers.",
            "",
            "| Model | Model identifier and version | Run started (UTC) | lvb version |",
            "|---|---|---|---|",
        ]
        for model in models:
            run = runs.get(model)
            if run is None:
                out.append(f"| {model} | not recorded | | |")
            else:
                out.append(f"| {model} | {run.get('model_id', '')} | {run.get('run_started_utc', '')} "
                           f"| {run.get('lvb_version', '')} |")
        out.append("")
    return "\n".join(out)


def write_csv(path: Path, results: list[SliceResult], agreement: TherapistAgreement, synthetic: bool = False) -> None:
    rows: list[list] = []

    def add(model, kind, value, metric, v, ci, n, note=""):
        lo, hi = ci
        if synthetic:  # every row says so, in case it is copied out of this file
            note = "; ".join(filter(None, ["synthetic sample data (not a real result)", note]))
        rows.append([model, kind, value, metric, _num(v), _num(lo), _num(hi), n, note])

    if agreement.raw.n:
        add("therapists", "overall", "All", "raw_agreement", agreement.raw.value, agreement.raw.ci, agreement.raw.n)
        add("therapists", "overall", "All", "kappa_judgement", agreement.kappa_judgement,
            agreement.kappa_judgement_ci, agreement.raw.n)
        add("therapists", "overall", "All", "kappa_error", agreement.kappa_error, agreement.kappa_error_ci,
            agreement.kappa_error_n)
        add("therapists", "overall", "All", "sound_error_rate", agreement.sound_error_rate,
            agreement.sound_error_rate_ci, agreement.sound_error_rate_n)
    for r in results:
        if r.recognition is not None:
            add(r.model, r.slice_kind, r.slice_value, "t1_recognised", r.recognition.value, r.recognition.ci,
                r.recognition.n)
        ed = r.error_detection
        if ed is not None:
            note = CALL_NOTES[ed.source]
            add(r.model, r.slice_kind, r.slice_value, "t2_errors_caught", ed.caught.value, ed.caught.ci,
                ed.caught.n, note)
            add(r.model, r.slice_kind, r.slice_value, "t2_false_alarms", ed.false_alarms.value,
                ed.false_alarms.ci, ed.false_alarms.n, note)
            add(r.model, r.slice_kind, r.slice_value, "t2_kappa", ed.kappa, ed.kappa_ci, ed.n, note)
        if r.phonetic is not None:
            metric = "t3_per_g2p_baseline" if r.phonetic.baseline else "t3_per"
            add(r.model, r.slice_kind, r.slice_value, metric, r.phonetic.value, r.phonetic.ci, r.phonetic.n)

    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")  # same bytes on every OS
        w.writerow(["model", "slice", "slice_value", "metric", "value", "ci_low", "ci_high", "n", "note"])
        w.writerows(rows)


def _num(x: float) -> str:
    return "" if x is None or math.isnan(x) else f"{x:.4f}"


# ---------------------------------------------------------------- CLI


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="lvb-report", description=__doc__.split("\n\n")[0])
    parser.add_argument("--labels", type=Path, default=DEFAULT_LABELS, help="therapist labels CSV")
    parser.add_argument("--predictions", type=Path, default=DEFAULT_PREDICTIONS,
                        help="directory with one <model>.csv per model")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Markdown report path (a .csv is written next to it)")
    parser.add_argument("--resamples", type=int, default=1000, help="bootstrap resamples (default 1000)")
    parser.add_argument("--seed", type=int, default=0, help="bootstrap random seed (default 0)")
    args = parser.parse_args(argv)

    try:
        clips = load_labels(args.labels)
        synthetic = is_synthetic(clips)  # also refuses a mix of made-up and real clips
        predictions = load_predictions(args.predictions)
        runs = load_run_info(args.predictions, predictions)
        results = evaluate(clips, predictions, n_resamples=args.resamples, seed=args.seed)
    except (DataError, FileNotFoundError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if synthetic:
        print(f"note: every clip is synthetic ('{SYNTHETIC_PREFIX}...'): these numbers are not real results",
              file=sys.stderr)
    for model, count in missing_answers(clips, predictions).items():
        print(f"warning: {model} has no answer for {count} clip(s); they count as wrong", file=sys.stderr)

    agreement = therapist_agreement(clips, n_resamples=args.resamples, seed=args.seed)
    markdown = render_markdown(clips, results, agreement, args.labels, args.resamples, args.seed,
                               predictions_path=args.predictions, runs=runs)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(markdown, encoding="utf-8", newline="\n")  # same bytes on every OS
    csv_path = args.out.with_suffix(".csv")
    write_csv(csv_path, results, agreement, synthetic=synthetic)

    overall = "\n".join(_table([r for r in results if r.slice_kind == "overall"], None, None))
    try:
        print(overall)
    except UnicodeEncodeError:  # e.g. a legacy Windows console code page
        pass
    print(f"\nWrote {args.out.as_posix()} and {csv_path.as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
