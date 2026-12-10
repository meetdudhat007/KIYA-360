# KIYA 360 — KNIT 360

CRM and ERP for the furnace business, rebuilt on Django 5.2, Next.js 16 and MySQL 8.4 (`DEC-063`). The Frappe build it replaces is kept in git history at commit `142c5cc`. `docs/rebuild/` lists every record type and rule it had, which is what the rebuild must match.

## Architecture & Layout

- `backend/` — Django 5.2 + Django REST Framework + Gunicorn (`backend/Dockerfile`, `backend/start.sh`): database models, business rules, `/api`, `/admin`, and single-instance scheduler (`manage.py run_scheduler`).
- `frontend/` — Next.js 16 standalone app (`frontend/Dockerfile`): UI screens, proxying `/api` and `/media` to `BACKEND_URL` (`http://backend:8000` in Docker, `http://127.0.0.1:8000` locally) so session and CSRF cookies remain same-origin.
- `infrastructure/docker-compose.dev.yml` — Isolated development stack (`mysql`, `backend`, `scheduler`, `frontend`), binding ports strictly to `127.0.0.1`.
- `infrastructure/production/` — Production stack (`docker-compose.yml`, `Caddyfile`, `.env.example`): Caddy reverse proxy with automatic HTTPS (`80`/`443`), Next.js standalone, Django under Gunicorn, MySQL 8.4 (isolated `internal: true` network, no public port), and the scheduler. See [docs/03-guides/publish_on_a_server.md](docs/03-guides/publish_on_a_server.md) for server deployment.

## Docker Setup (Development)

### 1. Configure environment variables

```bash
cp backend/.env.example backend/.env
```

Fill in `DJANGO_SECRET_KEY` and `DB_PASSWORD` in `backend/.env` (never commit `.env`). Generate a secret key with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

### 2. Build and start the full development stack

```bash
docker compose --env-file backend/.env -f infrastructure/docker-compose.dev.yml build
docker compose --env-file backend/.env -f infrastructure/docker-compose.dev.yml up -d --wait
```

Services started on `127.0.0.1`:
- Frontend (Next.js): http://127.0.0.1:3000 (proxies `/api` and `/media` to `backend:8000`)
- Backend API & Admin (Django): http://127.0.0.1:8000
- MySQL 8.4: `127.0.0.1:3307` (loopback only)
- Scheduler: background `manage.py run_scheduler` guarded by a MySQL advisory lock

Create the first admin user:

```bash
docker compose --env-file backend/.env -f infrastructure/docker-compose.dev.yml exec backend python manage.py create_admin you@example.com
```

### 3. Common Docker commands (Development)

- **Stop** (preserves `mysql-data`, `media`, and `static` volumes):

  ```bash
  docker compose --env-file backend/.env -f infrastructure/docker-compose.dev.yml down
  ```

- **Restart** services (or a single service):

  ```bash
  docker compose --env-file backend/.env -f infrastructure/docker-compose.dev.yml restart
  docker compose --env-file backend/.env -f infrastructure/docker-compose.dev.yml restart backend
  ```

- **View logs**:

  ```bash
  docker compose --env-file backend/.env -f infrastructure/docker-compose.dev.yml logs -f --tail 100
  docker compose --env-file backend/.env -f infrastructure/docker-compose.dev.yml logs -f backend scheduler
  ```

- **Check service status & health**:

  ```bash
  docker compose --env-file backend/.env -f infrastructure/docker-compose.dev.yml ps
  ```

- **Run migrations manually / check status**:

  ```bash
  docker compose --env-file backend/.env -f infrastructure/docker-compose.dev.yml exec backend python manage.py migrate
  docker compose --env-file backend/.env -f infrastructure/docker-compose.dev.yml exec backend python manage.py showmigrations
  ```

### Alternative: Host-run backend & frontend with MySQL in Docker

If you prefer running Django and Next.js directly on your machine while keeping MySQL in Docker:

```bash
docker compose --env-file backend/.env -f infrastructure/docker-compose.dev.yml up -d mysql --wait
python -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
npm --prefix frontend install
backend/.venv/Scripts/python.exe backend/manage.py migrate
backend/.venv/Scripts/python.exe backend/manage.py runserver 127.0.0.1:8000
npm --prefix frontend run dev
```

## Docker Setup (Production)

Production uses `infrastructure/production/docker-compose.yml` with isolated internal networks (`db` and `app`), non-root containers, Gunicorn, Caddy automatic HTTPS, and persistent volumes (`mysql-data`, `media`, `static`, `caddy-data`, `caddy-config`). Only Caddy exposes ports `80` and `443`.

```bash
cp infrastructure/production/.env.example infrastructure/production/.env
# Fill in SITE_HOST, DJANGO_SECRET_KEY, DB_PASSWORD, and GUNICORN_WORKERS
cd infrastructure/production
docker compose build
docker compose up -d --wait
docker compose exec backend python manage.py create_admin you@example.com
```

Production lifecycle commands (run inside `infrastructure/production`):
- **Status:** `docker compose ps`
- **Logs:** `docker compose logs -f --tail 100`
- **Restart:** `docker compose restart`
- **Stop (data safe):** `docker compose down` (never use `-v` on production unless intentionally wiping data)
- **Rebuild & update:** `docker compose up -d --build --wait`

See [docs/03-guides/publish_on_a_server.md](docs/03-guides/publish_on_a_server.md) for full VPS firewall, DNS, backup, and restore instructions.

## Checks

Run Django tests inside Docker:

```bash
docker compose --env-file backend/.env -f infrastructure/docker-compose.dev.yml exec backend python manage.py test
```

Run frontend checks:

```bash
npm --prefix frontend run lint
npx --prefix frontend tsc -p frontend/tsconfig.json --noEmit
```

## Troubleshooting

- **Backend fails with `Set DJANGO_SECRET_KEY in backend/.env`**: Copy `backend/.env.example` to `backend/.env` (or `infrastructure/production/.env.example` to `infrastructure/production/.env`) and set `DJANGO_SECRET_KEY` and `DB_PASSWORD`.
- **`DisallowedHost` (HTTP 400)**: Ensure the hostname you access is listed in `DJANGO_ALLOWED_HOSTS` (dev) or `SITE_HOST` (prod).
- **CSRF verification failed (HTTP 403)**: Ensure `DJANGO_CSRF_TRUSTED_ORIGINS` matches your browser URL (e.g. `http://localhost:3000` in dev or `https://<SITE_HOST>` in prod) and `SECURE_COOKIES=0` when testing over plain HTTP.
- **Scheduler exits with `Another scheduler instance already holds the lock`**: Expected protection against duplicate scheduler processes—only one `run_scheduler` instance may hold the MySQL advisory lock per database at a time.
- **Line-ending errors in `start.sh` on Windows**: `.gitattributes` enforces LF on `*.sh`; if edited locally on Windows, convert `backend/start.sh` to LF before rebuilding.

Read `AGENTS.md`, then `docs/PROJECT-STATE.md` and `.kiya/AI-HANDOFF.md`, before changing anything.
