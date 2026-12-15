# Little Voices Benchmark

[![Tests](https://github.com/pathakdeepanshu10/little-voices-benchmark/actions/workflows/tests.yml/badge.svg)](https://github.com/pathakdeepanshu10/little-voices-benchmark/actions/workflows/tests.yml)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-blue)](LICENSE)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)
![Methodology: v1 draft](https://img.shields.io/badge/methodology-v1%20draft-lightgrey)

<p align="center">
  <img src="docs/img/banner.svg" width="880" alt="Can speech AI understand a four-year-old? Indian children aged 2–6 name pictures, and speech therapists decide what counts as right. Telugu, Hindi and Indian English. Beside the text, a girl holds up a picture card of a rabbit and says the word while a speech therapist listens and a phone on the table records.">
</p>

**An open benchmark of how well speech AI understands Indian children aged 2–6, speaking Telugu, Hindi and Indian English, with speech therapists as the judges.**

Many companies sell speech AI that they say works for children. We know of no public, independent test of how well it works for young Indian children. The Little Voices Benchmark is that test: a public report card. Every model hears the same children's recordings, and speech therapists decide what the right answer is.

<p align="center">
  <img src="docs/img/tracks.svg" width="880" alt="One clip, three tracks, with example answers from three different kinds of AI. The picture shows a rabbit and the child says 'wabbit'. Track 1, recognition: an AI writes 'rabbit', which matches the picture, a pass. Track 2, error detection: an AI says 'mispronounced' and the therapists marked an error, a pass. Track 3, sound by sound: an AI hears [r æ b ɪ t] but the therapists heard [w æ b ɪ t], so one of five sounds is wrong (20%).">
</p>

| Track | The question | Who needs it |
|---|---|---|
| **1. Recognition** | Did the AI understand the word the child *meant*? | Voice apps, games, learning tools |
| **2. Error detection** | Did the AI *notice* when the child's word differed from the adult form, without false alarms? | Screening and speech-therapy tools |
| **3. Sound by sound** *(sound-level models only)* | Did the AI hear *exactly which sounds* the child made? | Detailed speech-diagnosis tools |

Each track is open to the models that can answer it:
- **Speech recognisers** write words, so they enter Tracks 1 and 2.
- **Phone recognisers** write sounds, so they enter Tracks 2 and 3.
- **A pronunciation checker** is told the word and only says *correct* or *mispronounced*, so it enters Track 2.

A model that does not say *correct* or *mispronounced* itself gets a Track 2 call worked out from its words or sounds, and the call is marked that way in every table. A track that a model cannot answer is shown as n/a, not as zero.

## Why the tracks are scored separately

Most speech AI is built to auto-correct. Writing "rabbit" when a child says "wabbit" passes Track 1, but it hides the mistake a therapist needs to see on Track 2. For a model that only writes words, every mispronounced word counts for one track or the other, never both. A single accuracy number would mix the two, so the benchmark reports them separately.

Track 2 asks only whether a model notices that a child's word differs from the adult form. It does not judge whether that difference is normal for the child's age: "wabbit" is common at age 3. What is typical for a child's age is a clinical judgement, and the benchmark leaves it to therapists.

<p align="center">
  <img src="docs/img/sample-two-skills.svg" width="880" alt="Chart of synthetic sample data for three models that write words. For such a model, writing the word the child meant hides how they said it. model-a, which auto-corrects, understood 83% of words but caught only 16% of errors. model-b, which writes what it hears, understood 54% and caught 75%. model-c understood 52% and caught 60%.">
</p>

<sub>The chart uses the made-up sample in [`data/sample/`](data/sample/). It explains the scoring and is **not** a result for any real model.</sub>

## How it works

<p align="center">
  <img src="docs/img/how-it-works.svg" width="880" alt="Inside an independent custodian, a child names a picture. Two speech therapists label the clip without seeing any AI output, and a third settles disagreements. Each AI model hears the same clip. The answers are compared with the therapists' labels. Only the scores are published, by track, language and age group, with 95% intervals.">
</p>

1. A child sees a picture and says one word. Because the picture is known, the intended word is known, even when a two-year-old is hard to understand.
2. Two speech therapists label each clip independently, without seeing any AI output. A third therapist settles disagreements, and how often the first two agree is published.
3. Every model hears the same audio with the same language hint and its default settings.
4. Each answer is compared with the therapists' labels. Scores are reported by track, language and age group, each with a 95% interval.

## Can it be trusted?

- **Speech therapists decide the right answers.** They spend their working days listening to young children. How often two of them agree is published too, so every model can be compared with a second therapist.
- **Test recordings are never released.** An independent custodian will hold them and publish only scores. This protects the children and stops anyone from training on the test.
- **Every model is treated the same.** Each model is scored under the same rules. Model makers never get a copy of the test set: paid services receive clips only to answer them, under an agreement not to keep them or train on them.
- **Parents own the recordings.** Consent covers this benchmark only, families can withdraw at any time, and recordings are never used to train any model.
- **Rules before results.** The methodology is published before any data is collected, and every later change is versioned.

Read more: **[METHODOLOGY.md](METHODOLOGY.md)** (tracks, labelling, scoring, independence) · **[CONSENT.md](CONSENT.md)** (children's data) · **[DATA.md](DATA.md)** (what data exists, who sees it, file formats) · **[PLAN.md](PLAN.md)** (the Fellowship year, month by month)

## Status

<p align="center">
  <img src="docs/img/roadmap.svg" width="880" alt="Done now: methodology, consent rules, scoring code for all three tracks, tests and model runners. During the Fellowship: the real test set, about 300 children in three languages, double-labelled by therapists and held by an independent custodian. Then: a public report card.">
</p>

No children's recordings have been collected for the benchmark yet, so no real results exist. Every score in this repository comes from the made-up sample.

The consent form and process in [CONSENT.md](CONSENT.md) are drafts. Before any child is recorded, partner organisations test them with parents and anganwadi workers in each language, and what changes because of that feedback is published.

[PLAN.md](PLAN.md) sets out what the Fellowship year delivers, month by month, and what could go wrong. Draft versions of the [labelling guide](docs/labelling-guide.md) and the [recording protocol](docs/recording-protocol.md) are written as starting points for the therapists and partner organisations to revise once they are recruited.

## Try the scoring code

```bash
pip install -e .
lvb-report
```

This scores the made-up sample in [`data/sample/`](data/sample/) and writes [`results/sample_results.md`](results/sample_results.md). The scoring needs only Python 3.11 or later and has no other dependencies. Run the tests with `python -m unittest`.

Running real models on audio needs extra packages (`pip install -e ".[runners]"`); see [METHODOLOGY.md §7](METHODOLOGY.md#7-running-the-models).

## What's in the repository

```
METHODOLOGY.md      the three tracks, therapist labelling, scoring rules, independence
CONSENT.md          parents' rights and how children's recordings are handled
DATA.md             data stages, who sees what, file formats
PLAN.md             the Fellowship year: outputs, timeline, workload, risks
CONTRIBUTING.md     how to run the tests, add a model or propose a change
docs/               draft labelling guide and recording protocol, figures, chart script
lvb/scorers/        one scorer per track (recognition, error detection, sound by sound)
lvb/agreement.py    therapist-vs-therapist agreement, the human reference for each track
lvb/report.py       the results table: model × track × language × age, with 95% intervals
lvb/ipa.py          splits IPA into phones and harmonises notation before comparison
lvb/runners/        play each clip to each model (speech and phone recognisers, a pronunciation checker)
data/sample/        made-up labels, and the answers of five invented models
results/            generated sample report (CSV and Markdown)
tests/              checks that each scorer gives the right answer on simple examples
```

## Who is behind this

The benchmark is led by Deepanshu Pathak ([LinkedIn](https://www.linkedin.com/in/deepanshu-pathak-ed/)). He co-founded Mimansa Play, a company that builds speech games and speech AI for young children. To keep the benchmark independent:

- Mimansa Play's own model is not scored in version 1.
- No Mimansa Play recordings, data or code are used. All code in this repository was written new for the benchmark.
- The test set is held by an independent custodian, not by Mimansa Play or the maintainers of this repository.

## License

Code and documentation are released under the [Apache License 2.0](LICENSE). Children's recordings are **not** part of this repository and are never released.
