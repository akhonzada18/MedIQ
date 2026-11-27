# AGENTS.md — Med IQ Repository Guide

## Repository Structure
- `backend/` — Django 5 + Django REST Framework API, PostgreSQL models, Django Admin customizations, and CSV/Excel MCQ bulk importer.
- `mobile/` — Expo (React Native + TypeScript) mobile client for iOS & Android using Expo Router.
- `.env.example` — Template of environment variable names (no raw secrets).

## Branching & Environments
- **Base Branch:** `main`
- **Feature / Fix Branches:** `feat/<slug>`, `fix/<slug>`, `docs/<slug>` (never commit directly to `main`).
- **Local Dev:**
  - Backend: `http://127.0.0.1:8000`
  - Mobile: Expo Dev Server (`8081`), configured via `EXPO_PUBLIC_API_URL`
  - Database: PostgreSQL via `DATABASE_URL` (or local SQLite fallback when unset)
- **Staging:** `TBD` (not yet provisioned; required env vars listed in `.env.example`)
- **Production:** `TBD` (target branch `main`; required env vars listed in `.env.example`)

## Core Domain Rules (Do Not Violate)
1. **Permanent MCQ IDs:** `Question.id` (UUID) and `Question.public_code` (`MIQ-XXXXXX`) are immutable.
2. **Editorial Publishing Gate:** Content statuses are `DRAFT`, `NEEDS_REVIEW`, `APPROVED`, `PUBLISHED`. Only `APPROVED` content may be transitioned to `PUBLISHED`. Student APIs must only expose `PUBLISHED` content.
3. **No Fabricated Medical Data:** Bulk or manual imports must never auto-generate missing correct answers, explanations, or references. Incomplete MCQs remain `DRAFT` or `NEEDS_REVIEW`.
4. **Multi-Paper Reuse & Deduplication:** One `Question` can be linked to multiple `PastPaper` records via `PastPaperQuestion`. Deduplication uses `Question.normalized_hash`.
5. **Protected Files:** Never modify `.env`, `Dockerfile*`, `docker-compose*`, or CI/CD workflows without explicit user approval.
