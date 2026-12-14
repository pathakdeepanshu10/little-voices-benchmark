"""One scorer per track. Each takes (clip, prediction) pairs and returns a result with a 95% interval.

A pair's prediction is ``None`` when the model produced no row for that clip.
That is a missing answer, and it counts as wrong, not as a skipped clip.

Which tracks a model enters depends on the kinds of answer it gives over all
of its clips (lvb.data.answer_kinds), so the evaluation passes ``kinds`` in.
"""

from lvb.scorers.error_detection import ErrorDetectionResult, score_error_detection
from lvb.scorers.phonetic import PhoneticResult, score_phonetic
from lvb.scorers.recognition import score_recognition
from lvb.stats import Proportion

__all__ = [
    "Proportion",
    "ErrorDetectionResult",
    "PhoneticResult",
    "score_error_detection",
    "score_phonetic",
    "score_recognition",
]
