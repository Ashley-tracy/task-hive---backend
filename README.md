# TaskHive Backend

FastAPI backend for Group 6's TaskHive, a personal task manager.

**Tech stack:** FastAPI · SQLAlchemy · Alembic · PostgreSQL · JWT (Bearer token) · Google OAuth

## Setup (local)
1. Clone: `git clone https://github.com/Ashley-tracy/task-hive-backend.git`
2. `python -m venv venv && source venv/bin/activate`
3. `pip install -r requirements.txt -r requirements-dev.txt`
4. Copy `.env.example` to `.env` and fill in the values
5. `alembic upgrade head` (creates the tables)
6. `uvicorn app.main:app --reload`
7. API docs: http://localhost:8000/docs (Swagger) and http://localhost:8000/redoc

Run the tests with `pytest tests/ -v --cov=app`.

## Environment variables

| Variable | Required | Purpose |
|---|---|---|
| `DATABASE_URL` | yes | `sqlite:///./tasky.db` locally; the Postgres connection string in production. `postgres://` and `postgresql://` URLs are converted to the psycopg driver automatically. |
| `SECRET_KEY` | yes (production) | Signs the JWTs. The app refuses to start against Postgres if this is left at the default. |
| `GOOGLE_CLIENT_ID` | for Google sign-in | Same OAuth client ID the frontend uses. Without it `/auth/google` returns 503. |
| `CORS_ORIGINS` | recommended | Comma-separated frontend origins allowed to call the API. Defaults to `*`. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | no | Token lifetime, default 60. |

## Deploying to Railway
1. Create a project from this GitHub repo and add a **PostgreSQL** service to the same project.
2. In the backend service's **Variables**, set `DATABASE_URL` (reference the Postgres service's `DATABASE_URL`), `SECRET_KEY`, `GOOGLE_CLIENT_ID` and `CORS_ORIGINS` (your Vercel URL).
3. Under **Settings → Networking**, generate a public domain.
4. `railway.toml` already runs `alembic upgrade head` and then starts uvicorn on `$PORT`. `/health` is the health check.
5. Open `https://<your-domain>/docs` to confirm the API is up.

## API documentation
Every endpoint is documented in the interactive docs at `/docs`, generated from the code:
summaries, request/response schemas with examples, and the error responses each route can return.
Protected routes need `Authorization: Bearer <token>`; use the **Authorize** button in Swagger.

| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/auth/register` | no | Create an account, returns a token |
| POST | `/auth/login` | no | Log in, returns a token |
| POST | `/auth/google` | no | Google sign-in with a Google ID token |
| GET | `/users/me` | yes | Current user's profile |
| GET | `/tasks` | yes | List tasks (`?search=&status=&priority=`) |
| POST | `/tasks` | yes | Create a task |
| GET | `/tasks/stats` | yes | Total / active / completed counts |
| GET | `/tasks/{id}` | yes | Get one task (owner only) |
| PUT | `/tasks/{id}` | yes | Replace a task (owner only) |
| DELETE | `/tasks/{id}` | yes | Delete a task (owner only) |
| GET | `/health` | no | Health check |

## Mocking and testing
- **Frontend mocking:** all request and response bodies are typed Pydantic models with examples, so
  `/openapi.json` is an accurate contract. A mock server can be generated from it without running the
  real backend: `npx @stoplight/prism-cli mock http://localhost:8000/openapi.json`.
- **Test mocking:** the database session, the current-user lookup and the Google token check are separate
  dependencies/functions, so tests replace them with `app.dependency_overrides` (see `tests/conftest.py`).
  The tests never touch a real database or Google.

## ERD
The schema is in [`docs/erd.dbml`](docs/erd.dbml). Paste it into [dbdiagram.io](https://dbdiagram.io/d) to render the
diagram, export a PNG to `docs/erd.png`, and add the share link below.

**Interactive diagram:** <PASTE THE DBDIAGRAM LINK HERE>

<!-- After exporting docs/erd.png, replace this comment with: ![ERD](./docs/erd.png) -->

### Relationships
- **User 1 — * Task** (via `Task.created_by`): every task belongs to exactly one creator.
- **User 1 — * Task** (via `Task.assignee_id`, optional): a task may optionally be assigned to a user.

### Constraints
- `users.email`: unique, not null
- `users.auth_provider`: `"local"` | `"google"`, default `"local"`
- `tasks.title`: not null, max 200 chars
- `tasks.status`: `"active"` | `"completed"`, default `"active"`
- `tasks.priority`: `"low"` | `"medium"` | `"high"` | `"urgent"`, default `"medium"`
- `tasks.created_by`: not null, FK to `users.id`
- `tasks.assignee_id`: nullable, FK to `users.id`

## Frontend integration
- Frontend repo: https://github.com/Ashley-tracy/task-hive-frontend
- Deployed frontend: https://task-hive-frontend-seven.vercel.app
- In the frontend, set `VITE_API_URL` to this API's public URL (for example the Railway domain) and
  `VITE_GOOGLE_CLIENT_ID` to the Google OAuth client ID.
- Add the frontend's URL to this API's `CORS_ORIGINS`, and to the OAuth client's *Authorized JavaScript origins* in Google Cloud Console.

## Team
- Ashley Tracy: Scrum Master + Integration
- Victor Wamalwa: Backend Lead
- Waleed Abdi: DevOps + Auth + Testing
- Morris Makau: Frontend Lead
