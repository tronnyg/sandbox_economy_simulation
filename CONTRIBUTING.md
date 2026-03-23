# Contributing

Thanks for your interest in contributing.

## Development Setup

1. Create and activate a virtual environment.
2. Install dependencies.
3. Run the app.

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
streamlit run main.py
```

## Project Workflow

- Keep simulation logic in `simulation/simulation.py`.
- Keep dashboard logic in `dashboard.py`.
- Keep world data in `world/resources/*.json` and `world/regions/*.json`.
- Prefer configuration changes in JSON over hardcoding values in Python.

## Pull Request Guidelines

- Keep changes focused and small.
- Include a clear summary of what changed and why.
- Update `README.md` and/or notebooks when behavior changes.
- Verify the app runs before opening a PR.

## Style Notes

- Follow existing code style and naming patterns.
- Add comments only where the intent is not obvious.
- Avoid unrelated refactors in the same PR.
