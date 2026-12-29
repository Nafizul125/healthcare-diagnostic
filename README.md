# CareFlow: Healthcare & Diagnostic Center Platform

Appointment booking, a live queue and an audited lab report workflow for a multi-branch diagnostic center. All data is fictional.

| | |
| --- | --- |
| Application | https://healthcare-diagnostic.vercel.app |
| API docs (Swagger) | https://healthcare-api-7xms.onrender.com/api/docs/ |
| Database design | [docs/ERD.md](docs/ERD.md) |
| OpenAPI schema | [docs/openapi.yml](docs/openapi.yml) |

The free backend sleeps when idle, so the first request can take about a minute.

## Demo accounts (password `Demo@12345`)

| User | Can |
| --- | --- |
| `admin` | See the branch dashboard and audit history |
| `reception` | Register patients, create sessions, book, check in, order tests |
| `doctor` | Run own queue, delay or cancel own session, order tests |
| `labtech` | Collect samples and enter results |
| `pathologist` | Approve or reject results |
| `patient` | Book, follow the queue, read approved reports |

## Highlights

- Race-safe booking: row lock plus partial unique constraints.
- Queue that shows position without exposing names, and resists double clicks.
- Lab workflow with role checks, optimistic locking and immutable approved reports.
- Append-only audit log protected by a database trigger.

Stack: React, Vite, Tailwind CSS, Django REST Framework, PostgreSQL, Render, Vercel.

## Run locally

Requirements: Python 3.12+, Node.js 20+, PostgreSQL.

Backend (PowerShell):

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env   # then edit the values
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

For a PostgreSQL server without SSL, add `DB_SSL_REQUIRE=False` to `.env`.

Frontend (second terminal):

```powershell
cd frontend
npm install
"VITE_API_URL=http://127.0.0.1:8000" | Out-File -Encoding ascii .env.local
npm run dev
```

Without `.env.local` the frontend uses the deployed API.

## Tests

```powershell
cd backend
python manage.py test
```

23 tests. The database user needs permission to create the temporary test database.

## Structure

```
backend/
  accounts/      users, roles, branches, login, demo data
  patients/      shared patient records
  appointments/  sessions, booking, queue, notifications
  lab/           test orders and approval workflow
  audit/         append-only history
  config/        settings, URLs, health, dashboard
frontend/src/    React screens
render.yaml      backend deployment
```

## Known limitations

Messages are simulated, there is no billing, updates use polling, and the frontend has no automated tests.
