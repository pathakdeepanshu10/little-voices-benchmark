"""Load and validate therapist labels and model predictions.

File formats are documented in DATA.md. Everything is plain CSV (UTF-8) so
that therapists and reviewers can open it in a spreadsheet.
"""

from __future__ import annotations

import csv
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from lvb.ipa import harmonise_phones

LANGUAGES = ("te", "hi", "en")
LANGUAGE_NAMES = {"te": "Telugu", "hi": "Hindi", "en": "Indian English"}
AGE_GROUPS = ("2-3", "4-5", "6")

# Therapist judgement for one clip.
JUDGEMENTS = ("correct", "close", "error", "no_response")

# A model's own Track 2 call, for models that make one (e.g. pronunciation checkers).
MODEL_CALLS = ("correct", "mispronounced")

# Where a model's phone string came from (Track 3).
PHONE_SOURCES = ("model", "g2p_baseline")

PREDICTION_STATUSES = ("ok", "unsupported")

LABEL_COLUMNS = (
    "clip_id",
    "language",
    "age_group",
    "intended_word",
    "accepted_variants",
    "adult_phones",
    "child_phones",
    "judgement",
    "sound_errors",
    "rater1_judgement",
    "rater2_judgement",
    "rater1_phones",
    "rater2_phones",
)

PREDICTION_COLUMNS = ("clip_id", "status", "text", "call", "phones", "phones_source")


@dataclass(frozen=True)
class Clip:
    """One recording: the final labels, plus what each of the two therapists wrote independently."""

    clip_id: str
    language: str
    age_group: str
    intended_word: str
    accepted_variants: tuple[str, ...]
    child_phones: tuple[str, ...]  # final transcription
    judgement: str  # final judgement
    sound_errors: str
    rater1_judgement: str
    rater2_judgement: str
    rater1_phones: tuple[str, ...] = ()
    rater2_phones: tuple[str, ...] = ()
    # Accepted adult pronunciations of the intended word, fixed per word before any model is run.
    adult_phones: tuple[tuple[str, ...], ...] = ()

    @property
    def attempted(self) -> bool:
        """True if the child said something (every track ignores 'no_response' clips)."""
        return self.judgement != "no_response"

    @property
    def has_error(self) -> bool:
        """True if therapists judged the word as not said correctly (Track 2 positive)."""
        return self.judgement in ("close", "error")

    @property
    def both_heard_a_response(self) -> bool:
        return self.rater1_judgement != "no_response" and self.rater2_judgement != "no_response"

    @property
    def raters_wrote_same_sounds(self) -> bool:
        """True if the two transcriptions are the same after notation harmonisation (lvb/ipa.py)."""
        return harmonise_phones(self.rater1_phones, self.language) == harmonise_phones(
            self.rater2_phones, self.language
        )

    @property
    def adjudicated(self) -> bool:
        """True if the two therapists disagreed on the judgement or the sounds, so a third therapist decided."""
        return self.rater1_judgement != self.rater2_judgement or not self.raters_wrote_same_sounds


@dataclass(frozen=True)
class Prediction:
    """One model's output for one clip.

    A model fills the field for the kind of answer it gives and leaves the
    others empty: ``text`` (models that write words), ``call`` (models that
    say correct / mispronounced themselves) or ``phones`` (models that write
    sounds).
    """

    clip_id: str
    status: str = "ok"
    text: str = ""
    call: str = ""
    phones: tuple[str, ...] | None = None
    phones_source: str = ""

    @property
    def supported(self) -> bool:
        return self.status != "unsupported"


@dataclass(frozen=True)
class AnswerKinds:
    """Which kinds of answer a model gives, judged over all of its predictions.

    This decides which tracks the model enters. It is decided once per model,
    not per group of clips, so a model that wrote nothing for, say, every
    2-3 year old scores 0% there instead of being shown as n/a.
    """

    text: bool  # words: Track 1, and a Track 2 call derived from them
    calls: bool  # its own correct / mispronounced calls: Track 2
    phones: bool  # sounds, including a G2P baseline: Track 3
    model_phones: bool = False  # sounds the model wrote itself (not a G2P baseline)

    @property
    def call_source(self) -> str | None:
        """Where the model's Track 2 calls come from: 'own', 'words' or 'sounds' (None: no Track 2).

        A model's own calls come first, then its words, then its sounds. Phones
        converted from text by a G2P tool are never used for a call.
        """
        if self.calls:
            return "own"
        if self.text:
            return "words"
        if self.model_phones:
            return "sounds"
        return None


def answer_kinds(predictions: Iterable[Prediction | None]) -> AnswerKinds:
    preds = [p for p in predictions if p is not None and p.supported]
    return AnswerKinds(
        text=any(p.text for p in preds),
        calls=any(p.call for p in preds),
        phones=any(p.phones is not None for p in preds),
        model_phones=any(p.phones is not None and p.phones_source == "model" for p in preds),
    )


class DataError(ValueError):
    """Raised when an input file breaks the format in DATA.md."""


def split_phones(value: str) -> tuple[str, ...]:
    """Phones are written space-separated, e.g. 'w æ b ɪ t'."""
    return tuple(value.split())


def split_alternatives(value: str) -> tuple[tuple[str, ...], ...]:
    """Accepted pronunciations are separated by '|', e.g. 'æ p ə l | ɛ p ə l'."""
    return tuple(split_phones(v) for v in value.split("|") if v.strip())


def _read_rows(path: Path, required: tuple[str, ...]) -> list[tuple[int, dict[str, str]]]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in required if c not in (reader.fieldnames or [])]
        if missing:
            raise DataError(f"{path}: missing column(s): {', '.join(missing)}")
        # Line 1 is the header, so data starts on line 2.
        return [
            (line, {k: (v or "").strip() for k, v in row.items() if k is not None})
            for line, row in enumerate(reader, start=2)
        ]


def _check(cond: bool, path: Path, line: int, message: str) -> None:
    if not cond:
        raise DataError(f"{path}:{line}: {message}")


def load_labels(path: str | Path) -> list[Clip]:
    path = Path(path)
    clips: list[Clip] = []
    seen: set[str] = set()
    words: dict[tuple[str, str], tuple[int, tuple]] = {}  # (language, word) -> (first line, word-level labels)
    for line, row in _read_rows(path, LABEL_COLUMNS):
        cid = row["clip_id"]
        _check(bool(cid), path, line, "empty clip_id")
        _check(cid not in seen, path, line, f"duplicate clip_id {cid!r}")
        seen.add(cid)
        language = row["language"]
        _check(language in LANGUAGES, path, line, f"language must be one of {LANGUAGES}")
        _check(row["age_group"] in AGE_GROUPS, path, line, f"age_group must be one of {AGE_GROUPS}")
        for col in ("judgement", "rater1_judgement", "rater2_judgement"):
            _check(row[col] in JUDGEMENTS, path, line, f"{col} must be one of {JUDGEMENTS}")
        _check(bool(row["intended_word"]), path, line, "empty intended_word")
        phones = split_phones(row["child_phones"])
        if row["judgement"] != "no_response":
            _check(bool(phones), path, line, "child_phones is required when the child responded")
        for rater in ("rater1", "rater2"):
            if row[f"{rater}_judgement"] != "no_response":
                _check(bool(row[f"{rater}_phones"]), path, line,
                       f"{rater}_phones is required when {rater} heard a response")
        # The third therapist only decides where the first two disagree.
        r1, r2 = row["rater1_judgement"], row["rater2_judgement"]
        _check(r1 != r2 or row["judgement"] == r1, path, line,
               f"both therapists said {r1!r}, so judgement must be {r1!r} too")
        rater1_phones = split_phones(row["rater1_phones"])
        rater2_phones = split_phones(row["rater2_phones"])
        same = harmonise_phones(rater1_phones, language)
        if rater1_phones and same == harmonise_phones(rater2_phones, language):
            _check(harmonise_phones(phones, language) == same, path, line,
                   "both therapists wrote the same sounds, so child_phones must match them")
        variants = tuple(v.strip() for v in row["accepted_variants"].split("|") if v.strip())
        adult = split_alternatives(row["adult_phones"])
        _check(bool(adult), path, line, "adult_phones is required: the adult pronunciation of the intended word")
        # Accepted spellings and adult pronunciations are fixed once per word, before any model is run.
        key = (language, row["intended_word"])
        first_line, first = words.setdefault(key, (line, (variants, adult)))
        _check(first == (variants, adult), path, line,
               f"accepted_variants and adult_phones are fixed per word, but {row['intended_word']!r} "
               f"has different ones on line {first_line}")
        clips.append(
            Clip(
                clip_id=cid,
                language=language,
                age_group=row["age_group"],
                intended_word=row["intended_word"],
                accepted_variants=variants,
                child_phones=phones,
                judgement=row["judgement"],
                sound_errors=row["sound_errors"],
                rater1_judgement=r1,
                rater2_judgement=r2,
                rater1_phones=rater1_phones,
                rater2_phones=rater2_phones,
                adult_phones=adult,
            )
        )
    if not clips:
        raise DataError(f"{path}: no clips found")
    return clips


def load_prediction_file(path: str | Path) -> dict[str, Prediction]:
    path = Path(path)
    preds: dict[str, Prediction] = {}
    for line, row in _read_rows(path, PREDICTION_COLUMNS):
        cid = row["clip_id"]
        _check(bool(cid), path, line, "empty clip_id")
        _check(cid not in preds, path, line, f"duplicate clip_id {cid!r}")
        status = row["status"] or "ok"
        _check(status in PREDICTION_STATUSES, path, line, f"status must be one of {PREDICTION_STATUSES}")
        call = row["call"]
        _check(call == "" or call in MODEL_CALLS, path, line, f"call must be empty or one of {MODEL_CALLS}")
        source = row["phones_source"]
        phones = split_phones(row["phones"]) if row["phones"] else None
        if phones is not None:
            _check(source in PHONE_SOURCES, path, line, f"phones_source must be one of {PHONE_SOURCES}")
        preds[cid] = Prediction(
            clip_id=cid,
            status=status,
            text=row["text"],
            call=call,
            phones=phones,
            phones_source=source if phones is not None else "",
        )
    return preds


def load_predictions(directory: str | Path) -> dict[str, dict[str, Prediction]]:
    """Load every ``<model>.csv`` in a directory. The file name is the model name."""
    directory = Path(directory)
    files = sorted(directory.glob("*.csv"))
    if not files:
        raise DataError(f"{directory}: no prediction CSV files found")
    return {f.stem: load_prediction_file(f) for f in files}


def load_run_info(directory: str | Path, models: Iterable[str]) -> dict[str, dict]:
    """The ``<model>.run.json`` records that lvb-run writes next to each predictions file, where present."""
    import json

    info: dict[str, dict] = {}
    for model in models:
        path = Path(directory) / f"{model}.run.json"
        if path.exists():
            try:
                info[model] = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as e:
                raise DataError(f"{path}: not valid JSON ({e})") from None
    return info
