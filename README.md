# Med IQ

**Med IQ** is a mobile-first medical education and exam preparation platform built for medical students preparing for exams such as **MBBS, FCPS, USMLE, and PLAB**.

## Architecture Overview

- **Mobile (`mobile/`):** React Native + Expo (TypeScript), Expo Router, TanStack Query, Zustand, Light & Dark theme support.
- **Backend (`backend/`):** Python 3.12 + Django 5 + Django REST Framework + SimpleJWT + OpenAPI (`drf-spectacular`).
- **Database:** PostgreSQL 16 (configured via `DATABASE_URL`; falls back to SQLite for quick local dev/testing when `DATABASE_URL` is unset).
- **Admin (`backend/`):** Customized Django Admin with strict editorial workflow (`Draft → Needs Review → Approved → Published`) and a CSV/Excel bulk MCQ import wizard with source provenance and duplicate detection.
- **Media Storage:** Local filesystem in development; S3-compatible object storage in Staging/Production (`django-storages`).

## Environments

| Environment | Target Branch | API Base URL / Port | Required Env Var Names |
| :--- | :--- | :--- | :--- |
| **Local Dev** | `feat/*` (PRs into `main`) | Backend: `http://127.0.0.1:8000` / Mobile: Expo Dev Server (`8081`) | `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `DATABASE_URL`, `EXPO_PUBLIC_API_URL` |
| **Staging** | `TBD` (target base branch: `main`) | `TBD` | `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `DATABASE_URL`, `AWS_STORAGE_BUCKET_NAME`, `AWS_S3_ENDPOINT_URL`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `EXPO_PUBLIC_API_URL` |
| **Production** | `main` (`TBD` deployment target) | `TBD` | Same as Staging plus `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS` |

> Never commit raw secrets or `.env` files. Copy `.env.example` locally when running services.

## Quick Start (Local Development)

### 1. Backend (Django REST Framework)

```bash
cd backend
/opt/homebrew/bin/python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_mediq
python manage.py runserver 0.0.0.0:8000
```

- **Admin Panel:** `http://127.0.0.1:8000/admin/` (seeded demo admin credentials printed by `seed_mediq`)
- **OpenAPI / Swagger Docs:** `http://127.0.0.1:8000/api/docs/`
- **PostgreSQL:** Set `DATABASE_URL=postgres://mediq:mediq@localhost:5432/mediq` in your local environment to run against PostgreSQL instead of SQLite.

### 2. Mobile App (Expo React Native)

```bash
cd mobile
npm install
EXPO_PUBLIC_API_URL=http://127.0.0.1:8000/api/v1 npx expo start
```

### 3. Running Tests

```bash
# Backend
cd backend && source .venv/bin/activate && pytest

# Mobile
cd mobile && npm test
```
