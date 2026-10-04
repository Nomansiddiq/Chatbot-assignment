# Phase 6 — Testing & Evaluation

Phase 6 turns the prototype into a repeatable testable system. The suite covers the assignment's main evaluation dimensions: NLU, dialogue/core behaviour, recommendation correctness, latency, usability/accessibility regression checks, and failure cases.

## Automated checks

### 1. Unit/regression tests

```powershell
pytest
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

```powershell
rasa data validate
pytest
rasa train --force
rasa test nlu --nlu data/nlu.yml --cross-validation --folds 2 --no-plot
rasa test core --stories tests/test_stories.yml --fail-on-prediction-errors
```

The same sequence is automated in `.github/workflows/phase6-tests.yml`.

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
