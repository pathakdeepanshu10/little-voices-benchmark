"""Tiny builders so each test reads like the example it checks."""

from lvb.data import Clip, Prediction, split_alternatives, split_phones


def clip(
    word="rabbit",
    phones="w æ b ɪ t",
    judgement="error",
    clip_id="c1",
    language="en",
    age_group="2-3",
    variants=(),
    rater1=None,
    rater2=None,
    rater1_phones=None,
    rater2_phones=None,
    adult="r æ b ɪ t",
) -> Clip:
    return Clip(
        clip_id=clip_id,
        language=language,
        age_group=age_group,
        intended_word=word,
        accepted_variants=tuple(variants),
        child_phones=split_phones(phones),
        judgement=judgement,
        sound_errors="",
        rater1_judgement=rater1 or judgement,
        rater2_judgement=rater2 or judgement,
        rater1_phones=split_phones(phones if rater1_phones is None else rater1_phones),
        rater2_phones=split_phones(phones if rater2_phones is None else rater2_phones),
        adult_phones=split_alternatives(adult),
    )


def pred(text="", phones=None, call="", status="ok", source="model", clip_id="c1") -> Prediction:
    return Prediction(
        clip_id=clip_id,
        status=status,
        text=text,
        call=call,
        phones=split_phones(phones) if phones is not None else None,
        phones_source=source if phones is not None else "",
    )
