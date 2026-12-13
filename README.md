# Sneak Peek

Did your model sneak a peek at the answers? Sneak Peek is a budget-aware AI agent that checks whether a machine learning model's test score is real or fake.
It has 8 checks and a limited computing budget, so it picks each check carefully and reads the
result of the last one before choosing the next.

**Status:** project set up, nothing built yet. The full plan is in [`docs/PRD.md`](docs/PRD.md).
Work is tracked in GitHub issues, grouped into milestones M0 to M7. Do them in order.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
pytest -q
```

## How we work

1. Take the next open issue. Each one lists its files, a checklist and a "Done when" test.
2. Branch from `main` (for example `18-one-column-test`).
3. Finish the checklist, add tests, keep every number in `config/settings.yaml`.
4. Open a pull request that says `Closes #<issue number>`. CI must pass.

## Rules

- Nothing is hardcoded to one dataset or one model. Column roles come from the audit config.
- The agent never guesses. Missing inputs mean "not enough information".
- Numbers come from normal code. The AI only chooses checks and reads column descriptions.
- Folders appear only when an issue needs them. We do not keep empty placeholder files.
