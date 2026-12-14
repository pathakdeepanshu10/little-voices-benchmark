"""Track 3 - Sound by sound: did the model hear exactly what the child said?

The therapists write the sounds the child made, e.g. [w æ b ɪ t]. The model's
phone string is compared with it using the standard Phone Error Rate (PER):

    PER = (substitutions + deletions + insertions) / number of therapist phones

It is the same Levenshtein edit distance used for word error rate, applied to
phones. Lower is better. [r æ b ɪ t] against [w æ b ɪ t] gives 1 / 5 = 20%.

Who enters: models that write sounds (phone recognisers). Models that only
write words are shown as n/a.

Optional G2P baseline: a word model's text can be converted to phones by a
separate grapheme-to-phoneme tool (``lvb-run --g2p``). That does not measure
what the model heard. If the model wrote "rabbit" for "wabbit", the tool gives
the dictionary form /r æ b ɪ t/, so the score mostly shows how far the child
was from the adult word. It is labelled "G2P baseline" wherever it appears.

Before comparing, both sides go through the same small notation
harmonisation (lvb/ipa.py), e.g. 'ɡ' = 'g' and 'tʃ' = 'ʧ', so that writing
habits are not counted as hearing errors.

Included clips: the child said something and the model supports the
language. A missing phone string on an included clip counts as an empty
answer (every therapist phone missed).
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from lvb.data import AnswerKinds, Clip, Prediction, answer_kinds
from lvb.ipa import harmonise_phones
from lvb.stats import bootstrap_interval

Pair = tuple[Clip, "Prediction | None"]


def edit_distance(ref: Sequence[str], hyp: Sequence[str]) -> int:
    """Levenshtein distance between two phone sequences (unit costs)."""
    prev = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, start=1):
        cur = [i]
        for j, h in enumerate(hyp, start=1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (r != h)))
        prev = cur
    return prev[-1]


def error_rate(items: Sequence[tuple[float, float]]) -> float:
    """Total edits / total reference phones, over all clips together."""
    total_ref = sum(n for _, n in items)
    return sum(e for e, _ in items) / total_ref if total_ref else float("nan")


@dataclass(frozen=True)
class PhoneticResult:
    edits: int
    ref_phones: int
    n: int  # clips
    baseline: bool  # True if any phones came from a G2P conversion of text
    ci: tuple[float, float]

    @property
    def value(self) -> float:
        return self.edits / self.ref_phones if self.ref_phones else float("nan")


def score_phonetic(
    pairs: Iterable[Pair], n_resamples: int = 1000, seed: int = 0, kinds: AnswerKinds | None = None
) -> PhoneticResult | None:
    """Return None if the model does not enter Track 3 (it gives no phones).

    ``kinds`` says what the model answers over all of its clips (see
    lvb.data.answer_kinds). If it is not given, it is worked out from these pairs.
    """
    pairs = list(pairs)
    kinds = kinds or answer_kinds(p for _, p in pairs)
    if not kinds.phones:
        return None
    items: list[tuple[int, int]] = []
    baseline = False
    for clip, pred in pairs:
        if not (clip.attempted and (pred is None or pred.supported)):
            continue
        hyp = pred.phones if pred is not None and pred.phones is not None else ()
        if pred is not None and pred.phones_source == "g2p_baseline":
            baseline = True
        # Same notation harmonisation on both sides (see lvb/ipa.py).
        ref = harmonise_phones(clip.child_phones, clip.language)
        hyp = harmonise_phones(hyp, clip.language)
        items.append((edit_distance(ref, hyp), len(ref)))
    return PhoneticResult(
        edits=sum(e for e, _ in items),
        ref_phones=sum(n for _, n in items),
        n=len(items),
        baseline=baseline,
        ci=bootstrap_interval(items, error_rate, n_resamples=n_resamples, seed=seed),
    )
