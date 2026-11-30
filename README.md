# Social Media Backend (FastAPI + SQLite)

## 1) Install Python
Use Python 3.10 or newer.

## 2) Create and activate a virtual environment
Windows PowerShell:
```powershell
py -m venv .venv
.venv\\Scripts\\Activate.ps1
```
macOS/Linux:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

## 3) Install packages and run
```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open API documentation: http://127.0.0.1:8000/docs

SQLite database `social_media.db` is created automatically in the project folder.

## Authentication
Register at `POST /auth/register`, then login at `POST /auth/login`.
Copy the returned `access_token`. In Swagger, click **Authorize** and enter:
`Bearer YOUR_TOKEN`

## Main endpoints
- `POST /auth/register` — create account
- `POST /auth/login` — login and receive JWT
- `GET /users/me` — current profile
- `PATCH /users/me` — update bio
- `GET /users/{user_id}` — public profile
- `POST /posts` — create post
- `GET /posts` — feed (supports `skip` and `limit`)
- `GET /posts/{post_id}` — get one post
- `PATCH /posts/{post_id}` — edit own post
- `DELETE /posts/{post_id}` — delete own post
- `POST /posts/{post_id}/like` — toggle like/unlike
- `POST /posts/{post_id}/comments` — comment or reply (`parent_id`)
- `GET /posts/{post_id}/comments` — list comments
- `POST /users/{user_id}/follow` — toggle follow/unfollow
- `POST /posts/{post_id}/repost` — toggle repost/unrepost
- `GET /health` — health check

## Important before public deployment
Set a long random `SECRET_KEY` environment variable. Add database migrations (Alembic),
rate limiting, email verification, password reset, moderation/reporting, upload storage,
CORS allowlist, HTTPS, backups, and tests before production use.

This starter stores post text only. Image/video uploads and a dedicated share-link endpoint
can be added in the next version.
