# verdant-permit-intake-eval

> **SYNTHETIC DATA ONLY.** Every application, address, ordinance rule and flagger output in this
> repo is fictional and generated from a fixed seed. Nothing is Verdant data or municipal data.

An offline, deterministic, Python-stdlib-only measurement layer for human-in-the-loop permit-intake
flags. It scores one; it does not replace an intake checker.

## Run

```text
python -m unittest discover -s tests -v
python demo.py
python -m verdant_eval run --seed 42 --n 600
```

Outputs: `data/synthetic_permits_600.jsonl`, `reports/sample_report.json`, and
`reports/sample_report.md`.

## Sample numbers

- Tests: 18, OK
- Dataset SHA-256: `86022e00bb82cd02fab0d7d46e42d04631d096b55fd886081fb50791d2757f17`
- Overall precision: `0.8157`; recall: `0.8238`; F1: `0.8198`
- False flags/application: `0.1250`; missed-issue rate: `0.1762`
- ECE: `0.0859`; Brier: `0.1159`
- Setback recall delta (v2 - v1): `-0.3444`
- ADU parking precision: `0.7396`
- Recommended review threshold: `0.9`

## Layout

`verdant_eval/synth.py` contains the SYNTHETIC generator and simulated flagger; `metrics.py` contains
metric calculations; `report.py` builds JSON and Markdown reports; `cli.py` provides the command line;
`demo.py` runs the fixed sample; `tests/test_eval.py` contains the fixture and deterministic tests.
