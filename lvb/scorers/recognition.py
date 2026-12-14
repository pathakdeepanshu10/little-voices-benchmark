"""Track 1 - Recognition: did the model understand the word the child meant?

The child sees a rabbit and says "wabbit". A model that writes "rabbit" passes.
The model's text is compared with the intended word and its accepted
spellings. There is no transliteration and no conversion to sounds.

Who enters: models that write words. A model that gives no text at all
(a phone recogniser, or a pronunciation checker that is told the word) is
shown as n/a, not 0%.
Included clips: the child said something (not 'no_response') and the model
supports the clip's language.
Score: % of included clips where the model wrote the intended word.
"""

from __future__ import annotations

from collections.abc import Iterable

from lvb.data import AnswerKinds, Clip, Prediction, answer_kinds
from lvb.normalize import matches_intended
from lvb.stats import Proportion

Pair = tuple[Clip, "Prediction | None"]


def included(clip: Clip, pred: Prediction | None) -> bool:
    return clip.attempted and (pred is None or pred.supported)


def recognition_pass(clip: Clip, pred: Prediction | None) -> bool:
    text = pred.text if pred is not None else ""
    return matches_intended(text, clip.intended_word, clip.accepted_variants)


def score_recognition(pairs: Iterable[Pair], kinds: AnswerKinds | None = None) -> Proportion | None:
    """Return None if the model does not enter Track 1.

    ``kinds`` says what the model answers over all of its clips (see
    lvb.data.answer_kinds). If it is not given, it is worked out from these pairs.
    """
    pairs = list(pairs)
    kinds = kinds or answer_kinds(p for _, p in pairs)
    if not kinds.text:
        return None
    outcomes = [recognition_pass(c, p) for c, p in pairs if included(c, p)]
    return Proportion(k=sum(outcomes), n=len(outcomes))
