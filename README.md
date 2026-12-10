# Videoflix Backend

Django REST backend for Videoflix, a video streaming platform. Uploaded
videos are converted in the background into HLS streams (480p, 720p,
1080p). Users register with email activation and log in with JWT tokens
in HttpOnly cookies.

## Tech stack

- Python 3.12, Django 6.1, Django REST Framework
- Simple JWT with token blacklist (cookie based authentication)
- PostgreSQL as database
- Redis and django-rq for background jobs
- FFmpeg for the HLS conversion and the thumbnails
- Gunicorn, WhiteNoise and nginx
- Docker and Docker Compose

## Features

### User model
- Custom user model with **email as login**
- New users are **inactive** until the email address is confirmed
- Custom `UserManager` for users and superusers
- Admin panel: users are listed and searched by email

### Authentication
- Registration with an HTML activation email
- Account activation with a signed link (uid + token)
- Login with access and refresh token in **HttpOnly cookies**
- Logout puts the refresh token on a **blacklist** and deletes the cookies
- Token refresh sets a new access token cookie
- Password reset with an HTML email, links are valid for 24 hours

### Videos
- Upload in the Django admin (title, description, category, file)
- After the upload a background job converts the video with FFmpeg into
  HLS in 480p, 720p and 1080p and creates a thumbnail
- When a video is deleted, the original, the thumbnail and all HLS files
  are removed from the disk
- Video list, HLS playlist and HLS segments are only available for
  logged in users

## Security
- Passwords are hashed and checked by the Django password validators
- Generic error messages, so nobody can find out which email addresses
  are registered (also for the password reset)
- Activation and reset links use a signed token based on the
  `SECRET_KEY`; a reset link works only once
- Cookies: `HttpOnly`, `SameSite=Lax`, `Secure` in production
- Tokens are never returned in the response body
- HLS files are protected against path traversal (see below)
- Secrets are read from `.env` and never committed

## Setup with Docker

Requirements: [Docker Desktop](https://www.docker.com/products/docker-desktop/)
and Git.

Clone the repository:

```bash
git clone https://github.com/michael-zuend/videoflix-Backand.git
```

```bash
cd videoflix-Backand
```

Create the `.env` file from the template:

```bash
cp .env.template .env
```

Open `.env` and set at least `SECRET_KEY`, the `DB_*` values and the
`DJANGO_SUPERUSER_*` values. A secret key can be generated with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

As long as `EMAIL_HOST=smtp.example.com` is set, all emails are printed
to the backend log instead of being sent. For real emails enter the
SMTP data of your mail provider.

Start all containers:

```bash
docker compose up --build
```

The entrypoint collects the static files, runs the migrations, creates
the superuser and starts the RQ worker and Gunicorn. The backend is then
available at `http://127.0.0.1:8000`, the admin panel at
`http://127.0.0.1:8000/admin/`.

Show the emails (activation and reset links) in the log:

```bash
docker compose logs backend --tail 40
```

Stop all containers:

```bash
docker compose down
```

### Frontend

The frontend must run on `http://127.0.0.1:5500` (for example with Live
Server), because this address is set in `CSRF_TRUSTED_ORIGINS` and
`FRONTEND_URL`.

## Tests

The tests run inside the backend container against PostgreSQL:

```bash
docker compose exec backend python manage.py test
```

With coverage report:

```bash
docker compose exec backend coverage run --source=auth_app,video_app,core manage.py test
```

```bash
docker compose exec backend coverage report --omit="*/migrations/*,*/tests/*"
```

Current result: 34 tests, 95 % coverage.

## Endpoints

### Authentication

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/register/` | Register a new user, sends the activation email |
| GET | `/api/activate/<uidb64>/<token>/` | Activate the account |
| POST | `/api/login/` | Log in and set the JWT cookies |
| POST | `/api/logout/` | Blacklist the refresh token, delete the cookies |
| POST | `/api/token/refresh/` | Set a new access token cookie |
| POST | `/api/password_reset/` | Send the password reset email |
| POST | `/api/password_confirm/<uidb64>/<token>/` | Set a new password |

### Videos (login required)

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/video/` | List of all videos, newest first |
| GET | `/api/video/<movie_id>/<resolution>/index.m3u8` | HLS playlist |
| GET | `/api/video/<movie_id>/<resolution>/<segment>/` | HLS video segment |

`resolution` is `480p`, `720p` or `1080p`.

## Project structure

```text
auth_app/    user model, registration, login, password reset
video_app/   video model, FFmpeg task, signals, video API
core/        settings and main URL routing
```

## Design decisions

### Status codes
- **201 Created** for the registration, because a new user is created.
  **200 OK** is used for all other successful requests.
- **400 Bad Request** for invalid input, a wrong activation or reset link
  and a missing refresh cookie.
- **401 Unauthorized** when the refresh token is invalid or blacklisted,
  and for the video endpoints without login.
- **404 Not Found** for unknown videos, resolutions or segments.
- **405 Method Not Allowed** appears when a `POST` endpoint is opened in
  the browser: the browser sends `GET`. This is expected behaviour.

### Password reset always returns 200
`POST /api/password_reset/` answers with the same message, whether the
email exists or not. The email is only sent to active users. This way
nobody can find out which email addresses are registered
(user enumeration).

### Emails with HTML and plain text version
Every email has an HTML version and a plain text version for mail
clients without HTML. The plain text is created with `strip_tags`, which
also removes the link of the button. Therefore the link is added at the
end of the plain text version.

### Cookies instead of tokens in the response
Access and refresh token are only stored in HttpOnly cookies. JavaScript
cannot read them, so a cross-site scripting attack cannot steal them.
The frontend sends the cookies automatically with every request
(`CORS_ALLOW_CREDENTIALS = True`).

### Public auth endpoints
The auth views use `authentication_classes = []` and `AllowAny`, because
a user who registers or logs in has no valid token yet. All other views
require a login by default (`IsAuthenticated` in `REST_FRAMEWORK`).

### Background job for the conversion
Converting a video into three resolutions can take minutes. If this ran
inside the request, the upload would block until the end. Therefore a
`post_save` signal only puts a job into the Redis queue, and the RQ
worker does the FFmpeg work in the background.

- The job only gets the video id, not the object. The worker runs in its
  own process and loads the video fresh from the database.
- The job is queued with `transaction.on_commit`, so the worker never
  starts before the video is saved in the database.
- The thumbnail is saved with `update()` instead of `save()`. `save()`
  would fire the `post_save` signal again and start the conversion in
  an endless loop.

### FFmpeg settings
- `scale=-2:<height>` sets only the height; FFmpeg calculates the width,
  so the video is not distorted.
- `-pix_fmt yuv420p` forces the colour format that every browser can
  play. Without it, some videos were converted to `yuv444p`, which most
  browsers cannot play.
- Segments of 10 seconds and the playlist type `vod` (video on demand).

### Protection against path traversal
The playlist and segment views never build a path directly from the URL.
`get_hls_file` checks that the video exists and the resolution is
allowed, resolves the real path with `resolve()` and only returns the
file if it lies directly in the HLS folder of this video. A request like
`../../.env` therefore returns 404.

### Email settings for Django 6.1
Django 6.1 uses the new `MAILERS` setting. The old `EMAIL_*` settings are
not allowed together with `MAILERS`, so the email host from `.env` is
read into a lowercase helper variable that Django ignores.