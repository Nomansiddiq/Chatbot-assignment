# Phase 6 — Testing & Evaluation

Phase 6 turns the prototype into a repeatable testable system. The suite covers the assignment's main evaluation dimensions: NLU, dialogue/core behaviour, recommendation correctness, latency, usability/accessibility regression checks, and failure cases.

## Environment setup

The project uses Rasa 3.6.x. Rasa 3.6.x requires `packaging<21`, so the Phase 6 development dependencies intentionally use a compatible pytest/packaging combination.

From the activated project virtual environment:

```powershell
python -m pip install -r requirements-dev.txt
```

If you previously installed a newer pytest that upgraded `packaging`, rerun the command above so the environment is restored to the supported versions.

Verify:

```powershell
python -m pytest --version
python -m pip show packaging
```

## Automated checks

### 1. Unit/regression tests

```powershell
python -m pytest
```

Covers:

- budget filtering and ranking
- sustainability weighting
- ranking explanations and ordering
- flight API request validation and response contract
- form date/duration/budget validation
- action-server/API failure handling
- Streamlit search-button and accessibility regressions
- recommendation ranking latency for a small result set

The low-sustainability regression test explicitly verifies that the cheapest affordable sample flight remains ahead of a greener but more expensive flight under the 70% price / 30% carbon weighting.

### 2. Rasa project validation

```powershell
rasa data validate
```

### 3. NLU evaluation

For the full NLU evaluation used in CI:

```powershell
rasa test nlu --nlu data/nlu.yml --cross-validation --folds 2 --no-plot
```

The cross-validation approach evaluates all NLU examples across held-out folds rather than evaluating the model only on its training examples.

### 4. Core/dialogue evaluation

```powershell
rasa test core --stories tests/test_stories.yml --fail-on-prediction-errors
```

The acceptance stories cover greeting, trip-form activation, changing information, human handover, and fallback behaviour.

### 5. Full local Phase 6 run

Use the project script so the active virtual environment's pytest is selected:

```powershell
.\scripts\run_phase6_tests.ps1
```

It performs, in order:

1. Python/pytest environment check
2. Rasa validation
3. Python regression tests
4. fresh Rasa training
5. NLU cross-validation
6. Core acceptance tests

The same sequence is represented in `.github/workflows/phase6-tests.yml`.

## Interpreting the previous ranking failure

The original failure was:

```text
Expected: CA1
Actual:   GA2
```

The repository's current `api/ranking.py` normalises both price and carbon among the budget-filtered results before applying the configured weights. With the Phase 6 sample data:

- CA1: price score `1.0`, carbon score `0.0` → low-preference score `0.70`
- GA2: price score `0.5`, carbon score `1.0` → low-preference score `0.65`

Therefore CA1 is correctly ranked first. If the local machine still reports GA2 first, the local checkout is not using the current repository version of `api/ranking.py`; pull/synchronise the latest `main` before changing the test expectation.

## Manual usability/accessibility checks

Before the final report, manually verify in Streamlit:

1. A new user can start with **Plan a trip** or another quick-start action.
2. After all trip slots are complete, **Find my trip options** is visible without typing a flight command.
3. Search results show price, carbon, ranking score and ranking reason.
4. Colour-coded emissions also have text labels, so colour is not the only signal.
5. Buttons are keyboard reachable and have visible labels.
6. Starting a new conversation clears previous trip/search state.
7. API/Rasa downtime produces a readable error rather than a crash.
8. Invalid dates, duration, budget, and same-city routes are rejected with recovery guidance.

## Evaluation evidence for the report

Keep the generated `results/` output from CI/local testing. Record:

- NLU precision/recall/F1 from the Rasa report
- core/story success and prediction errors
- recommendation unit-test results
- measured ranking latency
- manual usability/accessibility findings
- API failure-case results

These results provide the evidence base for the Phase 6 evaluation section of the assignment report.
