# CareCompass

A personal preventive-care guide. Tell it your age, sex, health conditions and
when you last had each checkup, and it builds a care plan showing what's
overdue, what's due soon, and what's up to date. Then it finds the best nearby
providers for each item, checked against your insurer's real network directory.

![CareCompass demo: entering details, the care plan, ranked providers, and dark mode](docs/demo.gif)

> ⚠️ Portfolio project. Not medical advice. The demo person is made up; provider
> names come from public directories (NPI Registry, Humana).

## Screenshots

| Care plan | Ranked providers | Dark mode |
|---|---|---|
| ![Care plan with overdue, due soon and up-to-date items](docs/plan.png) | ![Top providers with network, new-patient and quality details](docs/providers.png) | ![The care plan in dark mode](docs/dark.png) |

## How it works

```
Rules engine (plain, tested code)  →  decides WHAT care is due and WHEN
AI assistant (Claude + tools)      →  answers questions by calling the two layers above
Provider ranking (plain code)      →  top 5 nearby providers: in network, new patients, distance, quality
Web interface (Flask)              →  your care plan, ranked providers, calendar reminders
```

The rules engine is deliberately kept separate from the AI. Medical schedules
must be correct every time, so they come from tested code based on published
guidelines (USPSTF, CDC, ADA, AAO). The AI explains them but never decides them.

## Real data sources (all free, no API keys)

- **NPI Registry (CMS)**: every US healthcare provider, searched by specialty and ZIP
- **Humana provider directory**: a public FHIR API that insurers must publish under the CMS
  Interoperability Rule. Gives each doctor's networks, new-patient status, and quality and
  cost-efficiency ratings
- **US Census Geocoder** and **Zippopotam.us**: addresses and ZIP codes to map coordinates, for distance

Insurance checks cover Humana for now. Employer plans aren't required to publish directories, so
users with other insurance are told to confirm when they call.

## The assistant

"Ask CareCompass" sends your question to Claude (Opus 5.5) with two tools: `get_care_plan`
and `find_providers`. Claude decides which to call, and the Anthropic SDK's tool runner
runs the loop. The tools are the same tested functions the page uses and only see the
details you entered, so answers about schedules, doctors and insurance come from real
data rather than the model's memory.

## Run it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export ANTHROPIC_API_KEY=...  # optional: turns on the assistant (console.anthropic.com)
python -m carecompass.app    # web app at http://127.0.0.1:5001
python -m carecompass.demo   # or print a demo care plan in the terminal
python -m pytest             # run the tests
```

## Roadmap

- [x] Phase 1: Rules engine + tests
- [x] Phase 2: Web interface
- [x] Phase 3: Doctor search (NPI Registry), calendar export, call scripts
- [x] Phase 3b: Provider ranking with real insurance network data (Humana)
- [x] Phase 4: AI assistant using Claude with tool use
- [ ] Phase 5: Insurance sandbox (CMS Blue Button 2.0), reminders, deployment
