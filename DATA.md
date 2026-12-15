# Data: what exists, who sees it, and file formats

## Data by stage

| Stage | Data | Who sees it |
|---|---|---|
| **Now, in this repo** | A spreadsheet of made-up rows ([`data/sample/`](data/sample/)) showing how scoring works | Public |
| **During the Fellowship** | The real test set: about 300 children, three languages, recorded through partner NGOs, clinics and preschools, each clip labelled by two therapists | The audio is never public. An independent custodian holds it, and only scores are published |
| **Never used** | Recordings collected for a product or for any other purpose | Nobody |

## The sample data is synthetic

Every row in `data/sample/` is invented. Clip IDs start with `syn-`. Whenever every clip is synthetic, the report generator marks its output that way: a warning at the top of the report and on screen, and a note on every row of the CSV. It refuses a labels file that mixes synthetic and real clips. The five sample "models" are not real products. They act out the three kinds of model the benchmark scores, and three common behaviours of word models:

| Sample model | What it gives | Tracks it enters | Behaviour it imitates |
|---|---|---|---|
| `model-a-autocorrects` | words | 1, 2 † | Writes the word the child *meant*. Strong on Track 1, misses errors on Track 2. |
| `model-b-literal` | words | 1, 2 † | Writes what it *hears*. Catches errors on Track 2 but fails Track 1 on them. Does not support English. |
| `model-c-mixed` | words | 1, 2 † | Somewhere in between, with more random mistakes. |
| `model-d-phones` | sounds (IPA) | 2 ‡, 3 | A phone recogniser. Hears most sounds but misses many details, such as length and aspiration, so its derived Track 2 call raises many false alarms. |
| `model-e-checker` | its own call | 2 | A pronunciation checker. It is told the picture's word and only says *correct* or *mispronounced*. Misses some subtle close attempts. Like every pronunciation checker in [METHODOLOGY.md §7](METHODOLOGY.md#7-running-the-models), it does not support Telugu. |

† Track 2 call worked out from the model's words. ‡ Track 2 call worked out from the model's sounds. See [METHODOLOGY.md §4.2](METHODOLOGY.md#42-track-2-who-counts-as-an-error).

The sample covers 45 clips: 15 per language, spread across the three age groups, with 3 "no response" clips. 8 clips went to a third therapist: 6 where the two therapists' judgements differed, and 2 where only their transcriptions did.

## File formats

All files are UTF-8 CSV, so they open in any spreadsheet. Phones are IPA, written space-separated (`w æ b ɪ t`). A multi-character phone such as `t̪ː` counts as one unit.

### `labels.csv`: therapist labels, one row per clip

| Column | Meaning | Example |
|---|---|---|
| `clip_id` | Unique clip code (no personal information) | `syn-en-01` |
| `language` | `te`, `hi` or `en` | `en` |
| `age_group` | `2-3`, `4-5` or `6`, in completed years | `2-3` |
| `intended_word` | The word for the picture | `rabbit` |
| `accepted_variants` | Other accepted spellings, separated by `\|` | `kukka` |
| `adult_phones` | How adults say the intended word. Other common forms are separated by `\|`. Used for the Track 2 call of models that write sounds. | `r æ b ɪ t` |
| `child_phones` | What the child actually said: the final transcription (empty for no response) | `w æ b ɪ t` |
| `judgement` | Final judgement: `correct`, `close`, `error`, `no_response` | `error` |
| `sound_errors` | Which sounds were wrong, for people reading the file. The scores do not use it. | `r>w` |
| `rater1_judgement` | First therapist's independent judgement | `error` |
| `rater2_judgement` | Second therapist's independent judgement | `error` |
| `rater1_phones` | First therapist's independent transcription (empty if they heard no response) | `w æ b ɪ t` |
| `rater2_phones` | Second therapist's independent transcription | `w æ b ɪ t` |

If the two therapists' judgements differ, or their transcriptions differ after the notation harmonisation in [`lvb/ipa.py`](lvb/ipa.py), the clip went to a third therapist, and `judgement` and `child_phones` hold the final decision. Where the two agree, the final columns must match them; the loader checks this. The `rater` columns are used only to publish how often the therapists agreed (the human reference); the models are scored against the final columns.

`accepted_variants` and `adult_phones` belong to the word, not the clip. Therapists fix them before any model is run, and the loader checks that they are the same for every clip of a word. How each column is filled in is described in the draft [labelling guide](docs/labelling-guide.md).

### `predictions/<model>.csv`: one file per model, one row per clip

A model fills only the column for the kind of answer it gives, and leaves the others empty. Which tracks it enters follows from that, judged over all of its rows:

| Column | Meaning | Filled by | Example |
|---|---|---|---|
| `clip_id` | Matches `labels.csv` | every model | `syn-en-01` |
| `status` | `ok`, or `unsupported` if the model does not cover the clip's language | every model | `ok` |
| `text` | The model's transcript, unchanged. Used for Track 1, and for a derived Track 2 call unless the model makes its own call. | models that write words | `Rabbit.` |
| `call` | The model's own Track 2 decision: `correct` or `mispronounced`. Not the same as the therapists' 4-way `judgement`. | models that make their own call, such as pronunciation checkers | `mispronounced` |
| `phones` | The sounds the model heard, IPA, space-separated. Used for Track 3. If the model wrote them itself and gives no words and no calls, they are also used for a derived Track 2 call. | models that write sounds | `w æ b ɪ t` |
| `phones_source` | `model` if the model wrote the phones itself. `g2p_baseline` if a separate tool converted the model's words (optional, [METHODOLOGY.md §4.3](METHODOLOGY.md#43-track-3-phone-error-rate)). | whenever `phones` is filled | `model` |

Pronunciation-checker runners, such as `azure-pronunciation`, fill `call`. A model that is given the intended word, such as a pronunciation checker, leaves `text` empty: writing the word back would prove nothing on Track 1. A clip with no row counts as a wrong answer, and `lvb-report` warns about it. The file name (without `.csv`) is the model name used in the report.

`lvb-run` also writes `<model>.run.json` next to the predictions. It records the runner, the model identifier and version, when the run started (UTC) and the `lvb` version. `lvb-report` lists these runs at the end of the report.

### Manifest for `lvb-run`

| Column | Meaning |
|---|---|
| `clip_id` | Clip code |
| `language` | `te`, `hi` or `en` |
| `audio_path` | Path to the audio file, relative to the manifest |
| `intended_word` | The word for the picture. Needed only for pronunciation checkers, which are told it. Other models never see it. Copy it from `labels.csv`, so that the checker is told exactly the word the therapists used. |

Audio files are never committed. The repository's `.gitignore` blocks common audio formats and `data/private/`.
