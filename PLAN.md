# Plan for the Fellowship year

This plan explains how the toolkit in this repository becomes a published report card. The Fellowship year runs for 12 months, from June 2027 to May 2028.

Nothing on this page has started yet. No children have been recorded, and no partner organisation, therapist or custodian has signed up. The numbers below are targets and estimates, and they will be checked in the first months.

## What exists at the end of the year

| Output | Who it is for |
|---|---|
| **A public report card.** Every model with a working runner ([METHODOLOGY.md §7](METHODOLOGY.md#7-running-the-models)) is scored on the tracks it can enter. Results are given for Telugu, Hindi and Indian English, and for children aged 2–3, 4–5 and 6 (in completed years). Each number has a 95% interval, shown next to how well two therapists agree with each other. | Parents, schools, app builders, model makers, policy makers |
| **The open toolkit, version 1.0.** This repository: the scoring code, the model runners, the tests and the report generator. | Anyone who wants to test speech AI on children's speech |
| **The labelling guide and recording protocol, version 1.** Both are tested in practice and written so that another team can use them for another language. The current drafts are [docs/labelling-guide.md](docs/labelling-guide.md) and [docs/recording-protocol.md](docs/recording-protocol.md). | Therapists and researchers working in other languages |
| **Methodology, version 2.** What worked, what did not, and what changes for the next round. | Anyone running a similar benchmark |
| **A plain-language summary** in Telugu, Hindi and English. It covers what the results mean for children, and what to ask before using speech AI with them. | Families, schools, therapists |
| **The private test set.** About 300 children's recordings, each labelled by two therapists. The custodian keeps it for yearly re-runs. It is never released. | The custodian only |

## Timeline

| Months | Work | Done when |
|---|---|---|
| 1–2 (June–July 2027) | - Confirm the custodian and the partner organisations.<br>- Recruit the therapists.<br>- Get the ethics review.<br>- Translate the consent form into Telugu, Hindi and English.<br>- Partner organisations test the consent form and process with parents and anganwadi workers in each language (two or three short sessions per language). The changes are published.<br>- Partners, therapists and the custodian finalise the recording protocol.<br>- Therapists turn the drafts into version 1 of the labelling guide.<br>- Therapists fix the word lists and draft each word's accepted spellings and adult pronunciations.<br>- Sign written agreements with paid speech services ([CONSENT.md](CONSENT.md), rule 6). | The ethics review is approved, the custodian agreement is signed, and the word lists are fixed |
| 3 | - Train the people who will run the recording sessions.<br>- Record the practice clips.<br>- Therapists practise on these clips, which are not in the test set, until they agree well enough ([labelling guide §6](docs/labelling-guide.md#6-process)). | The calibration target is met |
| 3–7 | - Record children at partner sites, a few families at a time.<br>- Two therapists label each batch within about two weeks.<br>- Check their agreement as each batch comes in. | About 300 children recorded and labelled |
| 8–9 | - Therapists freeze the accepted spellings and adult pronunciations.<br>- The custodian then runs every model and the scoring code. | Results for every model, track, language and age group |
| 10–11 | - Draft the report card.<br>- Each model maker sees its own scores two weeks before publication and may send a short response, which is published next to the scores. Scores do not change.<br>- Write and translate the plain-language summary. | The report card has been reviewed |
| 12 (May 2028) | - Publish the report card, methodology version 2 and toolkit version 1.0.<br>- Agree the yearly re-run with the custodian. | Everything is published |

## How big the work is

These are planning estimates. They will be checked during the first sessions.

| Part | Estimate |
|---|---|
| Children | About 300: about 100 per language, spread across the three age groups |
| Clips | Up to 20 pictures per child, so up to 6,000 clips. Fewer in practice, because young children do not name every picture. |
| Recording | About 75 hours of sessions (about 15 minutes per child), or about 15 children a week over five months |
| Labelling | Two independent labels per clip. At about a minute per label, that is about 200 therapist-hours. A third therapist also listens to every clip where the two differ, on the judgement or on any sound. For young children's words this may be a large share of clips. The practice round measures it, so that the extra time can be planned. |
| Model runs | About a dozen models, each on a few hours of audio in total. The open models run on one GPU at the custodian. |

## Who is needed

| Role | What they do | Status |
|---|---|---|
| Benchmark lead | Methodology, code, coordination and the report card | – |
| Speech therapists | Fluent in the clip's language. Two label every clip, and a third settles disagreements. Paid for their time. | To be recruited |
| Partner organisations | NGOs, clinics and preschools that families already know. They ask for consent and host the recording sessions. | To be confirmed |
| Custodian | An independent academic or non-profit institution. It holds the audio and labels, and runs the models and the scoring. | To be confirmed |
| Ethics review | Through the custodian or a partner organisation | To be arranged |

## What could go wrong

| Risk | Response |
|---|---|
| The ethics review or the custodian agreement takes longer than planned. | Both start in month 1. Recording waits for approval. If it slips, the recording window gets shorter and the number of children goes down; the quality rules stay the same. |
| Too few children in one language or age group. | Recruit through several partner organisations per language. The report gives the real numbers. A group that is too small is reported as too small, not padded out. |
| Young children do not answer. | Short sessions, breaks, and pictures that children know. Some "no response" clips are expected. They are left out of the scores, and the report says how many there were. |
| Therapists disagree too often. | Practice before labelling starts, an agreement check every week, and changes to the guide when needed. Agreement is published either way. |
| The recordings are poor. | A short checklist, a test recording at the start of each session, and a check the same day, so a session can be redone. |
| A paid speech service will not agree to delete the clips and not train on them. | The service is not tested, and the report card says so. Children's clips are never sent without that agreement. |
| A model changes after the run. | The model version and the run date are recorded. The yearly re-run catches up. |

## Main costs

The biggest cost is the therapists' time. The other costs are:
- recording visits, picture cards, and a good recorder for each site;
- translating the consent form and the summary;
- the custodian's secure storage and computing;
- paid speech services, at a few hours of audio each.

The exact amounts are in the funding application, not here.

## After the Fellowship

- **Yearly re-runs.** The custodian keeps the test set for as long as the consent form allows. It runs new model versions once a year, so the report card stays current.
- **More languages.** The guide, the protocol and the code are open, so a team working in another language can build its own test set the same way.
- **Open to every model maker.** Any model maker can ask to be included by providing an API or open weights ([METHODOLOGY.md §7](METHODOLOGY.md#7-running-the-models)).
