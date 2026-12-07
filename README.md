# Videoflix Backend

Django REST backend for Videoflix, a video streaming platform with HLS
(480p, 720p, 1080p), email activation and JWT authentication in HttpOnly
cookies.

> Work in progress. The video part and Docker setup follow.

## Implemented so far

### User model
- Custom user model with **email as login** (no username)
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

## Security
- Passwords are hashed and checked by the Django password validators
- Generic error messages, so nobody can find out which email addresses
  are registered (also for the password reset)
- Activation and reset links use a signed token based on the
  `SECRET_KEY`; a reset link works only once
- Cookies: `HttpOnly`, `SameSite=Lax`, `Secure` in production
- Tokens are never returned in the response body
- Secrets are read from `.env` and never committed

## Local setup

```bash
python -m venv env
```

```bash
env\Scripts\Activate.ps1
```

```bash
pip install -r requirements.txt
```

Create a `.env` file next to `manage.py`:

```text
SECRET_KEY=your-long-random-secret-key
DEBUG=True
FRONTEND_URL=http://127.0.0.1:5500
```

Generate a secret key:

```bash
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

```bash
python manage.py migrate
```

```bash
python manage.py runserver
```

## Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/register/` | Register a new user, sends the activation email |
| GET | `/api/activate/<uidb64>/<token>/` | Activate the account |
| POST | `/api/login/` | Log in and set the JWT cookies |
| POST | `/api/logout/` | Blacklist the refresh token, delete the cookies |
| POST | `/api/token/refresh/` | Set a new access token cookie |
| POST | `/api/password_reset/` | Send the password reset email |
| POST | `/api/password_confirm/<uidb64>/<token>/` | Set a new password |

## Design decisions

### Status codes
- **201 Created** for the registration, because a new user is created.
  **200 OK** is used for all other successful requests (login, logout,
  refresh, activation, password reset).
- **400 Bad Request** for invalid input, a wrong activation or reset link
  and a missing refresh cookie.
- **401 Unauthorized** when the refresh token is invalid or blacklisted.
- **405 Method Not Allowed** appears when an endpoint is opened in the
  browser: the browser sends `GET`, but these endpoints only accept
  `POST`. This is expected behaviour.

### Password reset always returns 200
`POST /api/password_reset/` answers with the same message, whether the
email exists or not. The email is only sent to active users. This way
nobody can find out which email addresses are registered
(user enumeration).

### Emails with HTML and plain text version
Every email has an HTML version (design from the frontend templates) and
a plain text version for mail clients without HTML. The plain text is
created with `strip_tags`, which also removes the link of the button.
Therefore the link is added at the end of the plain text version, so the
email can be used in every mail client.

### Cookies instead of tokens in the response
Access and refresh token are