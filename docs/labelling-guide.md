# Labelling guide (draft)

Version 0.1, December 2026. **This is a starting point for the therapists, not the final guide.** Before labelling starts, the therapists who will label the test set review it, change it where they disagree, and agree on version 1 ([METHODOLOGY.md §3](../METHODOLOGY.md#3-therapist-labelling-the-ground-truth)). After that, every change gets a new version number. If a change affects clips that are already labelled, those clips are labelled again.

The examples come from the made-up sample in [`data/sample/labels.csv`](../data/sample/labels.csv). Square brackets show what the child said, for example [wæbɪt]. Slashes show the adult form, for example /ræbɪt/.

## 1. What each therapist writes

Each therapist listens to the clip on their own. They do not see the other therapist's labels or any AI output. They listen as often as they need to, with headphones, and write:

| Column | What to write |
|---|---|
| `rater1_judgement` / `rater2_judgement` | `correct`, `close`, `error` or `no_response` (section 2) |
| `rater1_phones` / `rater2_phones` | What the child said, sound by sound, in IPA (section 3). Leave it empty for no response. |

Where the two therapists differ, a third therapist writes the final `judgement` and `child_phones` (section 6). `sound_errors`, such as `r>w`, is a note for human readers. The scores do not use it.

Each clip should hold one attempt at the word. If a clip holds more than one attempt, send it back to be cut again. Do not choose an attempt yourself.

## 2. Judgement

| Judgement | Meaning | Examples from the sample |
|---|---|---|
| **correct** | An adult speaker of the child's language and region would accept the word as said right. | ball → [bɔl]; पानी → [paːniː]; పాలు → [paːlu] |
| **close** | The word is easy to recognise, and only one sound is slightly off: a nearby place for the same kind of sound, a lisp, or a missing aspiration, breathy voice or length. | sun → [θʌn]; घर → [gər]; మామిడి → [maːmidi] |
| **error** | A sound is replaced by a different kind of sound, or by one made at a clearly different place (k → t). Or a sound or syllable is left out or added, or more than one sound is off. | rabbit → [wæbɪt]; cat → [tæt]; spoon → [puːn] |
| **no_response** | The child does not attempt the word. They are silent, make only non-speech sounds such as laughing or crying, or say a different word (section 5). | snake; आम; కోడి |

A production that matches one of the word's adult pronunciations (section 4) is always **correct**, even if it differs from another adult form. For example, [pakʃi] is correct for పక్షి because it is one of that word's adult forms.

**Close** and **error** both count as errors on Track 2, so the line between them does not change any model's score. The two are kept apart because therapists use the distinction, and because the 4-way agreement between therapists is published.

### Where the line falls

| What changed | Judgement | Examples from the sample |
|---|---|---|
| A retroflex said as a dental or alveolar sound (ɖ → d, ɭ → l, ʂ → s) | close | మామిడి → [maːmidi]; నీళ్ళు → [niːlːu]; పక్షి → [paksi] |
| A nearby fricative (ʃ → s, s → ʃ), or a lisp (s → θ) | close | shoe → [suː]; सेब → [ʃeːb]; sun → [θʌn] |
| Missing aspiration or breathy voice (t̪ʰ → t̪, gʱ → g) | close | हाथी → [ɦaːt̪iː]; घर → [gər] |
| Missing length (lː → l) | close | – |
| A sound from the back of the mouth said at the front (k → t, g → d) | error | cat → [tæt]; कुत्ता → [t̪ut̪ːaː]; ఏనుగు → [eːnudu] |
| r said as w or l | error | rabbit → [wæbɪt]; tree → [twiː]; रोटी → [loːʈiː]; రొట్టె → [loʈːe] |
| A fricative said as a stop, or an affricate said as a fricative (f → p, tʃ → s, tʃʰ → s) | error | fish → [pɪs]; मछली → [məsliː]; చేప → [seːpa] |
| A flap said as a different kind of sound (ɽ → l) | error | चिड़िया → [tʃɪlɪjaː] |
| A sound or syllable left out | error | spoon → [puːn]; banana → [naːnə]; బంతి → [bat̪i] |
| A voiced sound said as voiceless, or the other way round (b → p, d̪ → t̪) | error | – |
| A vowel said as a different vowel that is not in any adult form | error | – |

In the made-up sample, the two invented therapists disagree on six judgements. The final labels show how these rules settle each one:

- "tree" → [twiː], close or error: **error**, because r was said as w.
- బంతి → [bat̪i], close or error: **error**, because a sound was left out.
- "banana" → [naːnə], error or close: **error**, because a syllable was left out.
- चिड़िया → [tʃɪlɪjaː], error or close: **error**, because ɽ was said as l.
- घर: one therapist heard [gər], close; the other heard [gʱər], correct. The third therapist heard no breathy voice: **close**.
- ఇల్లు: one therapist heard [ilːu], correct; the other heard [ilu], close. The third therapist heard the long l: **correct**.

## 3. Transcription

- Write what the child said, not what they meant.
- Write phones with spaces between them: `w æ b ɪ t`. Marks stay with their phone, so `t̪ʰ`, `lː` and `ẽː` are one phone each.
- Always mark these features when the child makes them, because they change meaning in these languages:
  - dental and retroflex sounds (t̪ d̪ against ʈ ɖ, and ɳ ɭ ʂ ɽ);
  - aspiration (ʰ) and breathy voice (ʱ);
  - length (ː) in Telugu and Hindi;
  - nasal vowels (◌̃) in Hindi.
- Do not mark stress or syllable breaks. The scoring ignores them.
- Some symbols count as the same in the scoring ([`lvb/ipa.py`](../lvb/ipa.py)), so either form is fine:
  - ɡ and g;
  - tʃ and ʧ, dʒ and ʤ;
  - the r-sounds r, ɹ, ɾ and ɻ;
  - `:` and `ː`.

  Length is ignored for English. Before labelling starts, the therapists review this table. They may add pairs that never change meaning in a language, such as v and ʋ in Telugu and Hindi. That matters for phone recognisers, whose sounds are compared with these symbols ([METHODOLOGY.md §8](../METHODOLOGY.md#8-known-limitations)).

### By language

- **Telugu.**
  - Mark long vowels (aː iː uː eː oː) and double consonants (kː lː ʈː ʋː).
  - Write వ as ʋ.
- **Hindi.**
  - ड़ is ɽ, ढ़ is ɽʱ, and ह is ɦ.
  - Mark aspirated sounds (pʰ t̪ʰ ʈʰ kʰ tʃʰ) and breathy-voiced sounds (bʱ d̪ʱ ɖʱ gʱ dʒʱ).
  - Do not write a vowel that the child did not say. घर is `gʱ ə r`, not `gʱ ə r ə`.
- **Indian English.**
  - Write the vowels as heard.
  - Many adult speakers use dental t̪ d̪ for "th" and ʋ for "v" or "w". These are adult forms, so list them in `adult_phones` (section 4) where they are common.

## 4. Once per word: accepted spellings and adult pronunciations

The therapists set two things for every word on the list:
- They draft them with the word list, before recording starts.
- They may extend them while labelling, for example with a regional form that many children say and that adults accept.
- They freeze them before any model is run.

Both are the same for every clip of the word, and the loader checks this.

| Column | What to write | Used for |
|---|---|---|
| `accepted_variants` | Other accepted spellings: native-script variants and common romanisations, separated by `\|`. For నీళ్ళు: `నీళ్లు\|neellu\|neelu` | Track 1: did the model write the word the child meant? |
| `adult_phones` | How adults in the recording regions say the word, in the same notation as the transcriptions. List every common form, separated by `\|`. For apple: `æ p ə l\|ɛ p ə l`. For పక్షి: `p a k ʂ i\|p a k ʃ i` | Track 2 for models that write sounds: a model that hears one of these forms has said *correct* ([METHODOLOGY.md §4.2](../METHODOLOGY.md#42-track-2-who-counts-as-an-error)) |

A word that the child says correctly should match one of its adult forms. If it does not, the adult form is probably missing a regional variant. Add the variant before any model is run.

## 5. A different word

If the child names the picture with a different word, the clip is not an attempt at the target word. Label it `no_response`, and it is left out of every track. This covers:
- a synonym, such as "bunny" for the rabbit picture;
- the word in another language, such as "dog" in a Telugu session for కుక్క.

This keeps Track 1 fair: a model that correctly writes "bunny" is not marked wrong for missing "rabbit". The cost is that the benchmark does not measure how models handle children switching between languages ([METHODOLOGY.md §8](../METHODOLOGY.md#8-known-limitations)).

## 6. Process

1. **Practice before labelling.** The therapists for each language label the same set of practice clips. These clips are recorded under the same consent rules and kept out of the test set. The therapists compare their labels, talk through every disagreement, and update this guide. The proposed target, for the therapists to confirm, is a Cohen's κ of at least 0.6 on error against correct for each pair of therapists before labelling starts. The custodian records which therapist gave each label, so it can check agreement pair by pair. The labels file used for scoring needs only the two labels.
2. **Labelling.** Clips arrive in batches. Two therapists label each clip on their own, without seeing any AI output.
3. **A weekly agreement check.** The custodian computes the same agreement figures that the report card publishes ([`lvb/agreement.py`](../lvb/agreement.py)) for each week's batch. If κ on error against correct falls below 0.6, the therapists meet, go through the disagreements, and update the guide if needed.
4. **The third therapist.** A third therapist listens to every clip where the first two differ, on the judgement or on the sounds. They see both labels and write the final `judgement` and `child_phones`. Like the first two, they never see any AI output.
5. **Where clips and labels stay.** Therapists listen through the custodian's secure system and do not download clips. The labels stay with the custodian. Therapists see only codes, never children's names.
