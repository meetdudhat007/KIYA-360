# KIYA 360 — KNIT 360

CRM and ERP for the furnace business, rebuilt on Django, Next.js and MySQL (`DEC-063`). The Frappe build it replaces is kept in git history at commit `142c5cc`. `docs/rebuild/` lists every record type and rule it had, which is what the rebuild must match.

## Layout

- `backend/` — Django 5.2 + Django REST Framework: the database, business rules and the `/api`.
- `frontend/` — Next.js 16: every screen. It forwards `/api` and `/media` to the backend, so the browser sees one site.
- `infrastructure/docker-compose.dev.yml` — the MySQL 8.4 server used in development.
- `infrastructure/production/` — the whole system on one server: Caddy (HTTPS), Next.js, Django with gunicorn, MySQL and the scheduler. How to publish it: `docs/03-guides/publish_on_a_server.md`.

## Running it on this PC

One time:

```bash
cp backend/.env.example backend/.env
```

Fill in `DJANGO_SECRET_KEY` and `DB_PASSWORD` in `backend/.env`. Then install:

```bash
python -m venv backend/.venv
```

```bash
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
```

```bash
npm --prefix frontend install
```

Each time:

```bash
docker compose --env-file backend/.env -f infrastructure/docker-compose.dev.yml up -d --wait
```

```bash
backend/.venv/Scripts/python.exe backend/manage.py migrate
```

```bash
backend/.venv/Scripts/python.exe backend/manage.py runserver 127.0.0.1:8000
```

```bash
npm --prefix frontend run dev
```

Open http://localhost:3000. Make the first account with `backend/.venv/Scripts/python.exe backend/manage.py createsuperuser`.

## Checks

```bash
backend/.venv/Scripts/python.exe backend/manage.py test --keepdb
```

```bash
npm --prefix frontend run build
```

Read `AGENTS.md`, then `docs/PROJECT-STATE.md` and `.kiya/AI-HANDOFF.md`, before changing anything.
