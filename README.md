# CareCompass

A personal preventive-care guide. Tell it your age, sex, health conditions and
when you last had each checkup, and it builds a care plan showing what's
overdue, what's due soon, and what's up to date.

> ⚠️ Portfolio project. Not medical advice. Uses fake demo data only.

## How it works

```
Rules engine (plain, tested code)  →  decides WHAT care is due and WHEN
AI agent (coming soon)             →  explains the plan and helps you book
Web interface (Flask)              →  enter your details, see your care plan
```

The rules engine is deliberately kept separate from the AI. Medical schedules
must be correct every time, so they come from tested code based on published
guidelines (USPSTF, CDC, ADA, AAO). The AI explains them but never decides them.

## Run it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python -m carecompass.app    # web app at http://127.0.0.1:5001
python -m carecompass.demo   # or print a demo care plan in the terminal
python -m pytest             # run the tests
```

## Roadmap

- [x] Phase 1: Rules engine + tests
- [x] Phase 2: Web interface
- [ ] Phase 3: Doctor search (NPI Registry), calendar export, call scripts
- [ ] Phase 4: AI agent with tool use
- [ ] Phase 5: Insurance sandbox (CMS Blue Button 2.0), reminders, deployment
