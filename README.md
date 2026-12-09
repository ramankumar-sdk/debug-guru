# 🐞 Debug Guru
A Python debugging tutor that gives **hints, not answers** — built for PromptWars x Vantix AI (Education track).

## Hint Ladder (enforced on the server)
1. **Nudge** – a question, nothing given away  2. **Locate** – the line and concept
3. **Approach** – how to fix, no finished code  4. **Solution** – the fix

## Features
- Rule-based detector using Python's `ast` — student code is **parsed, never executed**
- Patterns: indentation, missing colon, generic syntax, off-by-one `range(len(x)+1)`, `while True` without break, mutable default argument
- English / Hinglish hints
- Learning tracker (SQLite) highlighting weak concepts
- Input validation (5000 chars), rate limiting (60/min), CSP headers, XSS-safe UI (`textContent`), parameterised SQL
- Works fully offline, no API key needed

## Run
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py        # open http://127.0.0.1:5000
pytest -q            # run tests
```

## Roadmap
AI layer for full fixes and logic review · C/Java support · teacher dashboard · VS Code extension

Author: Raman Kumar Sah
