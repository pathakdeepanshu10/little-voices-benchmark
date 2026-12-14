"""How often the two therapists agreed with each other: the human reference.

Each model is compared with the therapists' final labels. Two therapists
compared with each other show what a trained human achieves on the same
clips. A model that agrees with the final labels about as well as the two
therapists agree with each other is working at about a therapist's level.
(The final labels were checked by a third therapist where the first two
disagreed, so this comparison slightly favours the model: matching the
therapists is a strong result, not a hard ceiling.)

- Track 2 reference: Cohen's kappa between the two therapists on error vs correct.
- Track 3 reference: the sound error rate between the two therapists'
  transcriptions (edits / average number of phones in the two).
- Track 1 needs no reference: the intended word comes from the picture.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from lvb.data import Clip
from lvb.ipa import harmonise_phones
from lvb.scorers.phonetic import edit_distance, error_rate
from lvb.stats import Proportion, bootstrap_interval, cohen_kappa


def _kappa_of(pairs: Sequence[tuple[str, str]]) -> float:
    return cohen_kappa([a for a, _ in pairs], [b for _, b in pairs])


@dataclass(frozen=True)
class TherapistAgreement:
    raw: Proportion  # clips where both gave the same 4-way judgement
    kappa_judgement: float  # 4-way: correct / close / error / no_response
    kappa_judgement_ci: tuple[float, float]
    kappa_error: float  # 2-way, the Track 2 question: error (close or error) vs correct
    kappa_error_ci: tuple[float, float]
    kappa_error_n: int  # clips where both therapists heard a response
    sound_error_rate: float  # Track 3 reference
    sound_error_rate_ci: tuple[float, float]
    sound_error_rate_n: int  # clips where both therapists heard a response
    adjudicated: int  # clips sent to a third therapist (judgement or sounds differed)


def _is_error(j: str) -> str:
    return "error" if j in ("close", "error") else "correct"


def therapist_agreement(clips: Sequence[Clip], n_resamples: int = 1000, seed: int = 0) -> TherapistAgreement:
    four_way = [(c.rater1_judgement, c.rater2_judgement) for c in clips]
    # The Track 2 and Track 3 references use only clips where both therapists heard a response.
    responded = [c for c in clips if c.both_heard_a_response]
    two_way = [(_is_error(c.rater1_judgement), _is_error(c.rater2_judgement)) for c in responded]
    sounds: list[tuple[float, float]] = []
    for c in responded:
        a = harmonise_phones(c.rater1_phones, c.language)
        b = harmonise_phones(c.rater2_phones, c.language)
        sounds.append((edit_distance(a, b), (len(a) + len(b)) / 2))
    return TherapistAgreement(
        raw=Proportion(k=sum(a == b for a, b in four_way), n=len(four_way)),
        kappa_judgement=_kappa_of(four_way),
        kappa_judgement_ci=bootstrap_interval(four_way, _kappa_of, n_resamples=n_resamples, seed=seed),
        kappa_error=_kappa_of(two_way),
        kappa_error_ci=bootstrap_interval(two_way, _kappa_of, n_resamples=n_resamples, seed=seed),
        kappa_error_n=len(two_way),
        sound_error_rate=error_rate(sounds),
        sound_error_rate_ci=bootstrap_interval(sounds, error_rate, n_resamples=n_resamples, seed=seed),
        sound_error_rate_n=len(sounds),
        adjudicated=sum(c.adjudicated for c in clips),
    )
