# Contributing

Thank you for helping. This benchmark is about young children, so two rules come before everything else:

- **Never commit audio or real labels.** Only the made-up sample data belongs in this repository. The `.gitignore` file blocks common audio formats and `data/private/`.
- **Sample data stays made up.** Every sample clip ID starts with `syn-`, and the report generator refuses a labels file that mixes made-up and real clips.

## Run the tests

```bash
pip install -e .
python -m unittest
lvb-report   # regenerates results/sample_results.md and .csv
```

The scoring code uses only the Python standard library and runs on Python 3.11 or later. The tests run offline: no model is downloaded and no audio is sent anywhere. Continuous integration fails if `results/` is out of date, so run `lvb-report` and commit its output whenever you change the scoring or the sample.

## Add a model

1. Write a runner in [`lvb/runners/`](lvb/runners/).
   - A speech or phone recogniser subclasses `Runner` and implements `transcribe`. Set `output = "phones"` if it writes sounds in IPA.
   - A pronunciation checker subclasses `Checker` and implements `judge`. It is told the intended word and returns `correct` or `mispronounced`.
2. Set `languages` to the languages the model really supports. Clips in other languages are marked unsupported and shown as n/a.
3. Use the model's public default settings, the shared 16 kHz mono audio (`load_audio_16k` or `wav_16k_bytes` in `lvb/runners/base.py`) and the shared language hint. Do not tune anything for this benchmark.
4. Import heavy libraries inside the runner's `__init__`, so the scoring code keeps working without them.
5. Register the runner in `RUNNERS` in [`lvb/runners/__init__.py`](lvb/runners/__init__.py), with a one-line description. Add offline tests for any parsing it does.
6. Paid APIs read keys from the environment or a local `.env` file, which git ignores. Never commit a key. Never send children's recordings to a paid API outside the custodian's agreement ([CONSENT.md](CONSENT.md), rule 6).

Model makers who want their model included can open an issue. They provide an API or open weights. They never get a copy of the test set.

## Change the methodology

Open an issue that explains the change and the reason for it. [METHODOLOGY.md](METHODOLOGY.md) is versioned. Once recording starts, any change that affects scores goes into a new version, and results scored under different versions are never mixed. A change never alters results that are already published.

## Writing style

Write plain English in short sentences, and make sure every claim can be checked. No number in this repository may look like a real result unless it is one.
