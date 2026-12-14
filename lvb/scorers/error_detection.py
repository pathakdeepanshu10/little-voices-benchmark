"""Track 2 - Error detection: did the model notice the child said it wrong?

Therapist side: a clip is an *error* if the final judgement is 'error' or
'close' (a close attempt is still not the adult form; a screening tool must
see it). 'correct' clips are the non-errors. 'no_response' clips are left out.

Model side: where the call comes from is decided once per model, over all of
its answers (lvb.data.AnswerKinds.call_source), in this order:
- 'own': a model that says 'correct' / 'mispronounced' itself, such as a
  pronunciation checker, is scored on those calls.
- 'words' (marked † in the report): a model that writes words gets
  'mispronounced' when its text does not contain the intended word, otherwise
  'correct'. An empty transcript is therefore 'mispronounced' too. For such a
  model, each mispronounced word counts for Track 1 or for Track 2, never
  both: writing "rabbit" for "wabbit" passes Track 1 and misses the error.
- 'sounds' (marked ‡): a model that only writes sounds gets 'mispronounced'
  when its sounds match none of the adult pronunciations the therapists wrote
  for the word (after the notation harmonisation in lvb/ipa.py), otherwise
  'correct'. This is strict: one misheard sound in a correctly said word is a
  false alarm.
A derived call is the simplest call an app built on that model could make
from its output. Derived calls are marked so that a recogniser is never
presented as a purpose-built error detector. A missing answer (no row for the clip, or no
call from a model that makes calls) counts as wrong.

Scores:
- errors caught   = flagged errors / all therapist-marked errors   (higher is better)
- false alarms    = flagged correct words / all correct words      (lower is better)
- agreement       = Cohen's kappa between model calls and therapists
A model that flags everything catches 100% of errors but also raises 100%
false alarms and gets kappa = 0, which is why the three are always shown together.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from lvb.data import AnswerKinds, Clip, Prediction, answer_kinds
from lvb.ipa import harmonise_phones
from lvb.scorers.recognition import recognition_pass
from lvb.stats import Proportion, bootstrap_interval, cohen_kappa

Pair = tuple[Clip, "Prediction | None"]


def included(clip: Clip, pred: Prediction | None) -> bool:
    return clip.attempted and (pred is None or pred.supported)


def matches_adult_form(clip: Clip, pred: Prediction) -> bool:
    """True if the sounds the model wrote match one of the word's adult pronunciations."""
    heard = pred.phones if pred.phones is not None and pred.phones_source == "model" else ()
    heard = harmonise_phones(heard, clip.language)
    return any(heard == harmonise_phones(form, clip.language) for form in clip.adult_phones)


def model_flags_error(clip: Clip, pred: Prediction | None, source: str) -> bool:
    """True if the model's answer amounts to 'mispronounced'. ``source`` is 'own', 'words' or 'sounds'."""
    if pred is None or (source == "own" and not pred.call):
        return not clip.has_error  # a missing answer is always wrong
    if source == "own":
        return pred.call == "mispronounced"
    if source == "words":
        return not recognition_pass(clip, pred)
    return not matches_adult_form(clip, pred)


def _kappa_of(pairs: list[tuple[bool, bool]]) -> float:
    return cohen_kappa([m for m, _ in pairs], [t for _, t in pairs])


@dataclass(frozen=True)
class ErrorDetectionResult:
    caught: Proportion
    false_alarms: Proportion
    kappa: float
    kappa_ci: tuple[float, float]
    source: str  # 'own', or derived from 'words' (†) or 'sounds' (‡)
    n: int

    @property
    def derived(self) -> bool:
        """True if the calls were worked out from the model's words or sounds."""
        return self.source != "own"


def score_error_detection(
    pairs: Iterable[Pair], n_resamples: int = 1000, seed: int = 0, kinds: AnswerKinds | None = None
) -> ErrorDetectionResult | None:
    """Return None if the model does not enter Track 2 (it gives no calls, words or sounds of its own).

    ``kinds`` says what the model answers over all of its clips (see
    lvb.data.answer_kinds). If it is not given, it is worked out from these pairs.
    """
    pairs = list(pairs)
    kinds = kinds or answer_kinds(p for _, p in pairs)
    source = kinds.call_source
    if source is None:
        return None
    calls: list[tuple[bool, bool]] = [  # (model flag, therapist flag)
        (model_flags_error(clip, pred, source), clip.has_error)
        for clip, pred in pairs
        if included(clip, pred)
    ]
    errors = [m for m, t in calls if t]
    corrects = [m for m, t in calls if not t]
    return ErrorDetectionResult(
        caught=Proportion(k=sum(errors), n=len(errors)),
        false_alarms=Proportion(k=sum(corrects), n=len(corrects)),
        kappa=_kappa_of(calls),
        kappa_ci=bootstrap_interval(calls, _kappa_of, n_resamples=n_resamples, seed=seed),
        source=source,
        n=len(calls),
    )
