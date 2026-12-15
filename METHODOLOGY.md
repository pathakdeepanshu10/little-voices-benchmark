# Methodology

Version 1 (draft, December 2026). This document fixes the rules *before* any real data is collected, so the results cannot be shaped after the fact.

**Contents:** [Scope](#1-scope) · [The three tracks](#2-the-three-tracks) · [Therapist labelling](#3-therapist-labelling-the-ground-truth) · [Scoring rules](#4-scoring-rules) · [Why test recordings are never released](#5-why-test-recordings-are-never-released) · [Independence](#6-independence) · [Running the models](#7-running-the-models) · [Limitations](#8-known-limitations)

---

## 1. Scope

| | Version 1 |
|---|---|
| Children | Aged 2–6, reported in three age groups by age in completed years: 2–3, 4–5 and 6 |
| Languages | Telugu, Hindi, Indian English |
| Task | Picture naming: the child sees a picture and says one word |
| Test set | About 300 children, recorded through partner NGOs, clinics and preschools during the Fellowship |
| Models | Open speech and phone recognisers (Whisper, IndicConformer, MMS, wav2vec2, Allosaurus), commercial speech-to-text APIs (Google, Sarvam), and a commercial pronunciation checker (Microsoft Azure pronunciation assessment). The full list is in §7. |

Single-word picture naming is used because the intended word is known from the picture. That makes Track 1 fair even when a two-year-old's speech is hard to understand.

## 2. The three tracks

Running example: the picture shows a **rabbit**, and the child says **"wabbit"**.

### Track 1. Recognition: "Did the AI understand what the child meant?"

- **Pass:** the model's text contains the intended word ("rabbit"), even though the child said "wabbit".
- **Compared how:** model text vs the intended word and its accepted spellings, after light normalisation (§4.1). There is no transliteration and no conversion to sounds.
- **Score:** % of clips where the model got the intended word right.
- **Who can enter:** models that write words. A model that is told the intended word, such as a pronunciation checker, cannot enter: writing the word back would prove nothing.
- **Who needs it:** voice apps, games and learning tools that talk with children.

### Track 2. Error detection: "Did the AI notice that the child said it wrong?"

- **Pass:** therapists marked "wabbit" as not correct, and the model says *mispronounced*.
- **Also required:** no false alarms. If the child says "rabbit" perfectly, the model must not flag it.
- **Score:** three numbers:
  - **errors caught:** % of therapist-marked errors the model flagged;
  - **false alarms:** % of correct words the model wrongly flagged;
  - **agreement:** Cohen's κ between the model's calls and the therapists' calls.
- **Who can enter:** models that say *correct* or *mispronounced* themselves, such as pronunciation checkers, and models that write words or sounds. For a model that writes words or sounds, the call is worked out from what it wrote (§4.2).
- **Who needs it:** screening and speech-therapy tools. Most speech AI is built to auto-correct, which hides the mistakes a therapist needs to see.
- **What it does not judge:** whether a difference is normal for the child's age. "Wabbit" is common at age 3. Track 2 asks only whether a model notices that a word differs from the adult form. What is typical for a child's age is a clinical judgement, left to therapists.

### Track 3 (sound-level models only). Sound by sound: "Did the AI hear exactly which sounds the child made?"

- **Pass:** the model's sounds match the therapists' transcription: [w æ b ɪ t].
- **Score:** Phone Error Rate (PER), the share of sounds the model got wrong compared with the therapists. [r æ b ɪ t] against [w æ b ɪ t] is 1 wrong out of 5 = 20%.
- **Who can enter:** models that write individual sounds (phone recognisers). Models that only write words are shown as n/a. Converting their words to sounds would not show what they heard. The one exception is the optional, clearly labelled G2P baseline (§4.3).
- **Who needs it:** tools that tell a therapist *which* sound a child struggles with (r → w).

A model can do well on Track 1 and badly on Track 2. "Understanding children" and "noticing their errors" are different skills, and the benchmark reports them separately. For a model that only writes words, the two pull against each other on every mispronounced word: writing "rabbit" for "wabbit" passes Track 1 and misses the error, and writing "wabbit" does the opposite. A model that makes its own call is not tied in this way.

A track that a model cannot answer is shown as **n/a**, never as zero.

## 3. Therapist labelling: the ground truth

Speech therapists spend their working days listening to young children, and they know what a two-year-old's "rabbit" can sound like. Their careful listening sets the right answer for every clip.

### Who labels

Qualified speech-language pathologists who are fluent in the clip's language. Two therapists label each clip, and a third settles disagreements.

### How

1. Each therapist listens to the clip **independently**, without seeing the other's labels and **without seeing any AI output**.
2. Each records:

   | Label | Example |
   |---|---|
   | Intended word (from the picture) | rabbit |
   | What the child actually said, sound by sound (IPA) | [w æ b ɪ t] |
   | Judgement | Correct / Close attempt / Error / No response |
   | Which sounds were wrong | r → w |

3. If the two therapists disagree on the judgement, a **third therapist** listens and decides. Disagreements on the transcription are settled the same way. Where the two agree, their label is final. Each therapist's own judgement and transcription are kept, so their agreement can be published.
4. Before labelling starts, therapists agree on a written guide for each language: the phone set, how to mark aspiration, length, retroflexion and dentals, and where the line between a close attempt and an error lies. A draft is in [docs/labelling-guide.md](docs/labelling-guide.md). They then calibrate on practice clips that are not part of the test set.
5. Before any model is run, therapists also fix two things for each word, the same for every clip of it: its **accepted spellings** (§4.1) and its **adult pronunciations**, meaning every common way adults in the recording regions say it, such as /æ p ə l/ and /ɛ p ə l/ for "apple" (§4.2).

If a child names the picture with a different word, such as a synonym ("bunny") or the word in another language, the clip is labelled *no response*: the child did not attempt the target word.

### Agreement is published

The benchmark publishes how often the two therapists agreed with each other. This is the **human reference** for each track:

| Track | Therapist vs therapist | Compared with the model's |
|---|---|---|
| 1. Recognition | not needed: the intended word comes from the picture | |
| 2. Error detection | Cohen's κ on error vs correct (raw agreement and κ on the 4-way judgement are published too) | κ |
| 3. Sound by sound | sound error rate between the two transcriptions | sound error rate |

A model that agrees with the final labels about as well as two therapists agree with each other is working at about a therapist's level. The final labels were checked by a third therapist wherever the first two disagreed, so this comparison slightly favours the model. Matching the therapists is a strong result, not a hard ceiling.

## 4. Scoring rules

All scoring code is in [`lvb/scorers/`](lvb/scorers/) and is tested in [`tests/`](tests/).

### 4.1 Track 1: matching the intended word

- Text is normalised: Unicode NFC, lower case, punctuation and symbols removed (including the Devanagari danda "।"), invisible zero-width characters removed.
- A clip passes if the intended word, or one of its **accepted spellings**, appears as a whole word in the model's text. "a rabbit" passes; "rabbits" and "wabbit" do not.
- Accepted spellings (native script, common romanisations, spelling variants such as నీళ్ళు / నీళ్లు) are fixed by the therapists per word **before** any model is run.
- No transliteration or conversion to sounds is applied by the scorer.

### 4.2 Track 2: who counts as an error

| Therapist judgement | Track 2 |
|---|---|
| Correct | not an error (a flag here is a false alarm) |
| Close attempt | **error**: not yet the adult form, and a screening tool must see it |
| Error | **error** |
| No response | left out |

Where the model's call comes from is decided once per model, over all its answers, in this order:

1. **Its own call.** A model that says *correct* or *mispronounced* itself (the `call` column in [DATA.md](DATA.md)) is scored on that call. A pronunciation checker is given the intended word, as a screening app would know which picture it showed, so it gives no text and does not enter Track 1.
2. **A call derived from its words (†).** A model that writes words gets *mispronounced* when its text does not contain the intended word (§4.1), otherwise *correct*. An empty transcript counts as *mispronounced*.
3. **A call derived from its sounds (‡).** A model that only writes sounds gets *mispronounced* when its sounds match none of the word's adult pronunciations (§3), after the notation harmonisation in §4.3. Otherwise the call is *correct*. A clip with no sounds counts as *mispronounced*. Sounds converted from text by a G2P tool are never used for a call.

A derived call is the simplest call an app built on that model could make from its output. It is marked in every table, so a recogniser is never presented as a purpose-built error detector. Both derived rules are deliberately simple and have no threshold to tune. The sound rule is strict: one misheard sound in a correctly said word is a false alarm (§8).

Of the models in §7, only Azure pronunciation assessment makes its own call, and only in Hindi and Indian English. As of December 2026, Azure does not offer pronunciation assessment for Telugu ([language list](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support?tabs=pronunciation-assessment)), and no other pronunciation checker in §7 covers it. All Telugu Track 2 results will therefore be derived.

The three Track 2 numbers are always shown together. A model that flags every word catches every error, but it also raises 100% false alarms and gets κ = 0.

### 4.3 Track 3: Phone Error Rate

- PER = (substitutions + deletions + insertions) ÷ number of phones in the therapists' transcription. This is the standard Levenshtein edit distance, applied to phones.
- Phones are compared as whole units: /t̪ː/ is one phone.
- Before comparing, the therapists' transcription and the model's phones go through the same small notation table ([`lvb/ipa.py`](lvb/ipa.py)), so writing habits are not counted as hearing errors. For example, 'ɡ' and 'g' are the same, 'tʃ' and 'ʧ' are the same, and the r-sounds ɹ, ɾ and ɻ count as one. Stress marks are ignored. Length marks are kept for Telugu and Hindi, where length changes meaning, and ignored for English.
- PER is computed over all clips together (total errors ÷ total phones), not as an average of per-clip rates.
- **Optional G2P baseline for word models.** A word model's text can be converted to phones by a separate open grapheme-to-phoneme tool (g2p_en for English, Epitran for Telugu and Hindi; `lvb-run --g2p`). This does **not** measure what the model heard. If the model wrote "rabbit" for "wabbit", the tool gives the dictionary form /r æ b ɪ t/, so the score mostly shows how far the child was from the adult word. It only shows how much of the child's actual sounds survive in the model's words. Wherever it appears it is labelled **"G2P baseline"** and must not be compared with phone recognisers. Conversion errors belong to the tool, not to the model.

### 4.4 What is left out, and margins of error

- "No response" clips are left out of every track.
- If a model does not support a language, those clips are left out of that model's scores and shown as **n/a**, not as zero. A model's overall scores then cover only the languages it supports, so models with different language support are compared on the language rows.
- A missing answer for a supported language counts as wrong on every track: a failed Track 1 clip, a wrong Track 2 call, and every sound missed on Track 3.
- Every number carries a **95% interval**: a Wilson interval for percentages, and a percentile bootstrap over clips (1,000 resamples, fixed seed) for κ and the sound error rates. Groups are small, so intervals are wide, and the report says so.
- Results are reported overall, by language and by age group.

## 5. Why test recordings are never released

1. **Children's privacy.** A voice is personal data. Young children cannot consent for themselves, and voice recordings can be re-identified. Keeping the audio private is the only safe default.
2. **A fair test.** Once a test set is public, models get trained on it, sometimes by accident through web scraping. Scores then measure memory, not skill. A private, custodian-held test set keeps the benchmark meaningful for years.
3. **The consent that families gave.** Families agree to their child's recording being used to *evaluate* models, not to its being published or used for training. See [CONSENT.md](CONSENT.md).

Only aggregate scores are published. (The only time a clip leaves the custodian is when a paid API answers it, §7.) The scoring code, the rules and the made-up sample data are public, so anyone can check *how* scores are computed.

## 6. Independence

The benchmark is only useful if no model maker can influence it. To keep it trustworthy:

1. **Every model is treated the same.** Each model is scored by the custodian under exactly the same rules. Model makers provide an API or open weights. They never get a copy of the test set or the per-clip labels. A paid API receives each clip only to answer it, under the agreement described in §7.
2. **An independent custodian holds the test set.** The custodian will be an independent academic or non-profit institution, **to be confirmed during the Fellowship**. The custodian:
   - receives the recordings directly from partner organisations and stores them securely;
   - runs every model on the clips and runs the scoring code from this repository;
   - releases only aggregate scores;
   - gives no one outside its named staff and the labelling therapists access to the audio or per-clip labels. That includes the maintainers of this repository. Therapists listen through the custodian's secure system and do not download clips. The only time a clip leaves the custodian is when it is sent to a paid API to be answered (§7).
3. **Therapists are blind** to model outputs: they never see any model's answers.
4. **Model makers can reply, not edit.** Each model maker sees its own aggregate scores two weeks before publication. It may send a short response, which is published next to the scores. Scores do not change.
5. **Only benchmark recordings are used.** The test set contains only recordings collected for this benchmark, under its consent rules. Recordings collected for a product or for any other purpose are never used. All code in this repository was written new for this project.
6. **Rules before results.** This methodology is published before data collection. Any change is versioned and explained in the repository history.
7. **The maintainers' own models are not scored in version 1.** The benchmark lead co-founded Mimansa Play, which builds speech AI for children. Mimansa Play's model is not part of version 1, and no Mimansa Play recordings, data or code are used.

## 7. Running the models

The runners in [`lvb/runners/`](lvb/runners/) play each clip to each model and record its answer. In the real benchmark they run at the custodian, next to the private audio.

| Model (`lvb-run --model`) | Provider | Output | Cost | Languages | Status |
|---|---|---|---|---|---|
| Whisper large-v3, large-v3-turbo, small (`whisper-*`) | OpenAI, open weights | words | free | te, hi, en | runner ready |
| IndicConformer 600M multilingual (`indicconformer`) | AI4Bharat, open weights | words | free | te, hi (no English) | runner ready |
| MMS 1B-all (`mms`) | Meta, open weights | words | free | te, hi, en | runner ready |
| wav2vec2 large 960h (`wav2vec2-en`) | Meta, open weights | words | free | en | runner ready |
| wav2vec2 XLSR-53 eSpeak (`xlsr-phones`) | Meta, open weights | **phones** | free | te, hi, en | runner ready |
| Allosaurus (`allosaurus`) | CMU, open weights | **phones** | free | te, hi, en | runner ready |
| Saaras v4 speech-to-text (`sarvam`) | Sarvam AI | words | paid API | te, hi, en | runner ready (needs an API key) |
| Cloud Speech-to-Text (`google`) | Google | words | paid API | te, hi, en | placeholder |
| Pronunciation assessment (`azure-pronunciation`) | Microsoft Azure | **own call** | paid API | hi, en (no Telugu) | runner written and tested offline; not yet run against the live service |

Word models enter Tracks 1 and 2. Their Track 2 call is derived from their text (†, §4.2). Phone recognisers write sounds, so they enter Track 3, and Track 2 through a call derived from their sounds (‡). They are shown as n/a on Track 1. The pronunciation checker enters Track 2 only. Its call is Azure's own verdict for the word: *correct* only if Azure finds no error in it. If Azure recognises no speech, the call is *mispronounced*, as for an empty transcript. As of December 2026, Microsoft documents that a word can be marked mispronounced when its accuracy score is below 60 out of 100 ([pronunciation assessment](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/how-to-pronunciation-assessment)). The benchmark adds no threshold of its own. `lvb-run --list` shows all runners.

Paid APIs send each clip to the provider's servers. In the benchmark they are run only by the custodian, under a written agreement that the provider does not keep the clips or use them for training, and never on children's recordings outside that arrangement. Families are told about this when they give consent ([CONSENT.md](CONSENT.md)).

Same conditions for every model:
- the same audio, 16 kHz mono;
- the same language hint;
- the model's public default settings, with no tuning per model or per clip. Any setting a runner has to choose, such as asking Azure for its verdict on each word, is fixed before any data is collected, is the same for every clip, and is explained in the runner's code;
- the model version and run date recorded with the results (`lvb-run` writes them next to each model's answers, and `lvb-report` lists them).

A pronunciation checker is also told the intended word, as a screening app would be, and nothing else.

```bash
pip install -e ".[runners]"          # torch, transformers, librosa, ...
lvb-run --model whisper-large-v3 --manifest clips.csv --out predictions/whisper-large-v3.csv
lvb-report --labels labels.csv --predictions predictions/ --out results/results.md
```

For the optional G2P baseline (§4.3), install `pip install -e ".[g2p]"` and add `--g2p` to `lvb-run` for a word model.

The manifest and predictions formats are in [DATA.md](DATA.md). Model makers who want to be included can provide an API or open weights. They never get a copy of the test set.

## 8. Known limitations

- **Single words only.** Version 1 does not test connected speech or conversation.
- **Small groups.** About 300 children gives roughly 100 per language and 100 per age group, and only about 30 in one language at one age. Intervals are wide, so results are reported as ranges, not leaderboard ranks, and languages and age groups are reported separately rather than in every combination.
- **Clips from the same child are related.** Most children will name several pictures. The intervals treat clips as independent, so they are somewhat too narrow. Resampling children instead of clips would fix this.
- **Transcription is partly subjective.** Even expert phonetic transcription varies, which is why the sound error rate between the two therapists is published as the human reference for Track 3.
- **Derived Track 2 calls are simple rules.** An app could use a looser rule, such as allowing one wrong sound. Any looser rule needs a threshold, and the benchmark does not tune one. The derived calls therefore show what a recogniser's raw output says about a child, not the best that a product built on it could do.
- **Calls derived from sounds also depend on notation.** A phone recogniser's sounds must match the therapists' symbols after the small harmonisation table in §4.3. A recogniser that writes [v] where the therapists write [ʋ], or never marks length, gets a false alarm on every such word, however well it heard. Its false-alarm rate is therefore an upper bound on its hearing errors. Before data collection, the therapists review the table and may add pairs that never change meaning in a language, such as v and ʋ in Telugu and Hindi.
- **Other words are left out.** If a child names the picture with a different word, or with the word in another language, the clip is left out (§3). Version 1 does not measure how models handle children who switch languages.
- **Dialects.** Telugu and Hindi vary by region. Recording sites and dialect notes are recorded, so this can be reported where numbers allow.
- **The optional G2P baseline is rough.** Grapheme-to-phoneme conversion of text is imperfect, especially for English, and it cannot recover sounds that the model's words have already corrected (§4.3).
