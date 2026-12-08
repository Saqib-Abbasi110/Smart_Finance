# Smart Personal Finance and Expense Management System

A local, multi-user app to record income and expenses, set budgets, get overspending
warnings and see where the money goes. Built for the SZABIST University Larkana Hackathon, Fall 2026.

**Stack:** Python 3.10+, Streamlit, SQLite, PyJWT, pandas, pytest, GitHub Actions

**Team:** Muhammad Saqib (2480110), Abdul Basit (2412151), Yasir Arafat (2412195)

> All demo data is fictional. Do not enter real bank credentials.

## Run it

**Windows:** install Python (tick "Add Python to PATH"), then double-click `run.bat`.

**Any system:**

```
python -m venv .venv
.venv\Scripts\activate            (Windows)
source .venv/bin/activate         (macOS or Linux)
pip install -r requirements-dev.txt
python -m scripts.seed_demo
streamlit run app.py
```

Open http://localhost:8501 if the browser does not open by itself.

| Demo user | Password |
|---|---|
| `ali_demo` | `Demo12345` |
| `sara_demo` | `Demo12345` |

`python -m scripts.seed_demo --reset` restores the two demo users and leaves other accounts alone.

## Test it

```
python -m pytest -v
```

Every test uses a temporary database, so the demo database is never touched.

**CI:** `.github/workflows/tests.yml` runs on every push and pull request.
To show CI catching an error, open Actions > Tests > Run workflow and tick the demo failure box.

## Design

```
ui/  and  app.py          Presentation   Streamlit pages, no business rules
        |  token + input
finance/services/         Business       validation, calculations, workflows
        |                   |
finance/auth/             Security       scrypt hashing, JWT, Guard (token -> user id)
        |
finance/repositories/     Data access    all SQL, always filtered by user_id
        |
finance/database.py       SQLite         schema, foreign keys, commit or rollback
```

`finance/container.py` builds the services and hands each one what it needs.

### Documented rules

| Topic | Rule |
|---|---|
| Money | Stored as whole paisa, so totals are exact. Amounts are from 0.01 to 1,000,000,000 with at most 2 decimals. |
| Transaction date | From 2000-01-01 to today. Future items belong in Recurring. |
| Net balance and savings | Net = income - expenses. Savings = net, but never below zero. |
| Budget period | Month, or week from Monday to Sunday. One budget per category per period. |
| Budget status | Below 80% ok, from 80% near, exactly 100% reached, above 100% exceeded. |
| Zero budget | Allowed. Any spending is "exceeded" and no percentage is shown. |
| Recurring | Weekly, monthly or yearly from the first due date. Short months use their last day. Each due item is posted once, when the user presses the button. Items missed while paused are skipped. |
| Category delete | Blocked while a transaction, budget or recurring rule uses it. |

### Security

- Passwords are hashed with scrypt and a random salt.
- JWT (HS256) claims: `sub` user id, `iat` issue time, `exp` expiry after 60 minutes, `jti` token id. Logout revokes the `jti`.
- Every protected service method validates the token first. The user id comes only from the token, never from the page.
- Another user's record gives the same "not found" error as a missing one.
- Composite foreign keys make SQLite itself refuse cross-user category references.
- The JWT secret comes from `FINANCE_JWT_SECRET`, or from a random git-ignored file made on first run.

Requirement-to-code-to-test mapping: [docs/TRACEABILITY.md](docs/TRACEABILITY.md)

## Known limits

- Refreshing the browser logs the user out, because the token lives only in the Streamlit session.
- There is no password reset or login attempt limit. Both would be needed before any use beyond a local computer.
