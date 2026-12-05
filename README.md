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

### Registration and activation
- `POST /api/register/` creates an inactive user and sends an activation email
- `GET /api/activate/<uidb64>/<token>/` activates the account
- HTML activation email based on the design template from the frontend

### Login
- `POST /api/login/` checks email and password of active users
- Access and refresh token are set as **HttpOnly cookies**
- Cookie based JWT authentication for all protected endpoints

## Security
- Passwords are hashed and checked by the Django password validators
- Generic error messages ("Please check your input."), so nobody can find
  out which email addresses are registered
- Activation links use a signed token (based on the `SECRET_KEY`)
- Cookies: `HttpOnly`, `SameSite=Lax`, `Secure` in production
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
SECRET_KEY=your-secret-key
DEBUG=True
FRONTEND_URL=http://127.0.0.1:5500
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
| POST | `/api/register/` | Register a new user |
| GET | `/api/activate/<uidb64>/<token>/` | Activate the account |
| POST | `/api/login/` | Log in and set the JWT cookies |