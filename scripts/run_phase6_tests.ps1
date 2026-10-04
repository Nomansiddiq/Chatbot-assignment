$ErrorActionPreference = "Stop"

Write-Host "=== Phase 6: Environment check ===" -ForegroundColor Cyan
python -m pytest --version
if ($LASTEXITCODE -ne 0) {
    throw "pytest is not available in the active Python environment. Run: python -m pip install -r requirements-dev.txt"
}

Write-Host "=== Phase 6: Rasa validation ===" -ForegroundColor Cyan

rasa data validate

if ($LASTEXITCODE -ne 0) {
    throw "Rasa data validation failed."
}

Write-Host "=== Phase 6: Python regression tests ===" -ForegroundColor Cyan

python -m pytest

if ($LASTEXITCODE -ne 0) {
    throw "Pytest failed."
}

Write-Host "=== Phase 6: Fresh model training ===" -ForegroundColor Cyan

rasa train --force

if ($LASTEXITCODE -ne 0) {
    throw "Rasa training failed."
}

Write-Host "=== Phase 6: NLU cross-validation ===" -ForegroundColor Cyan

rasa test nlu `
    --nlu data/nlu.yml `
    --cross-validation `
    --folds 2 `
    --no-plot `
    --out results/nlu

if ($LASTEXITCODE -ne 0) {
    throw "Rasa NLU evaluation failed."
}

Write-Host "=== Phase 6: Core acceptance tests ===" -ForegroundColor Cyan

rasa test core `
    --stories tests/test_stories.yml `
    --fail-on-prediction-errors `
    --no-plot `
    --out results/core

if ($LASTEXITCODE -ne 0) {
    throw "Rasa Core evaluation failed."
}

Write-Host "=== Phase 6 complete ===" -ForegroundColor Green

Write-Host "Review the generated results/ folder for NLU and Core reports."