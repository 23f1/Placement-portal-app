# Placement Portal Application (PPA)

A full-stack web application for **campus recruitment**. Institutes (Admin), **Companies**, and **Students** manage placement drives, applications, approvals, and reports in one place.

Built to replace spreadsheet/email workflows with role-based access, placement drives, eligibility checks, and background jobs.

---

## Roles & capabilities

### Admin (Institute Placement Cell)
- Pre-seeded superuser (no admin self-registration)
- Dashboard: students, companies, drives, pending approvals
- Approve / reject **company registrations**
- Approve / close **placement drives**
- View all applications; search companies and students
- Deactivate / blacklist companies and students
- Manage academic **branches**
- Trigger / monitor Celery background jobs

### Company
- Self-register company profile (pending admin approval)
- Dashboard: drives, applicants per drive
- Create placement drives **only after company is approved**
- View applications for own drives
- Shortlist / select / reject candidates
- Close approved drives

### Student
- Self-register and log in
- Edit profile (CGPA, branch, graduation year, contact)
- Browse **approved** placement drives
- Filter / search drives; eligibility checks (branch, CGPA, year)
- Apply to drives (one application per drive)
- View application status and placement history
- Export application history (Celery job when available)

---

## Key concepts

| Term | Meaning |
|------|---------|
| **Placement Drive** | A recruitment event created by a company (job title, description, eligibility, deadline, status) |
| **Application** | A student’s application to a **drive** (not to a bare company) |
| **Drive status** | `Pending` → `Approved` → `Closed` |
| **Application status** | `Applied` → `Shortlisted` → `Selected` / `Rejected` |

---

## Technology stack

| Layer | Technology |
|-------|------------|
| Backend API | Flask |
| Auth | Flask-Security-Too (token-based) + Argon2 |
| ORM / DB | SQLAlchemy + **SQLite** (created programmatically) |
| Frontend | Vue.js 3 (CDN SPA) + Vue Router |
| UI | Bootstrap 5 |
| Caching | Redis (Memurai on Windows); SimpleCache fallback |
| Background jobs | Celery + Redis |
| Entry template | Jinja2 `index.html` only (SPA shell) |

No other CSS frameworks or databases are used.

---

## Project structure

```
.
├── main.py                 # Flask app, seed data, SPA routes
├── celery_app.py           # Celery config + beat schedule
├── requirements.txt
├── start_celery_worker.bat # Windows Celery worker
├── start_celery_beat.bat   # Windows Celery beat (schedules)
├── backend/
│   ├── models.py           # User, Company, Student, PlacementDrive, Application, …
│   ├── api.py              # REST API blueprint (/api/*)
│   ├── tasks.py            # Celery tasks
│   └── workers.py
├── static/
│   ├── css/style.css
│   └── js/
│       ├── app.js          # Vue components
│       └── router.js       # Routes + auth guards
├── templates/
│   └── index.html          # SPA entry (CDN Vue/Bootstrap)
└── instance/
    └── ppa.sqlite3         # SQLite DB (auto-created)
```

---

## Prerequisites

- **Python 3.11+** (tested with 3.11–3.14; use project `.venv`)
- **Redis** (Windows: [Memurai](https://www.memurai.com/) on `127.0.0.1:6379`)
- Optional: Git

---

## Setup

### 1. Virtual environment & dependencies

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

> **Note:** `setuptools` is pinned below 81 because `passlib` (used by Flask-Security) still needs `pkg_resources`.

### 2. Redis (Memurai)

Ensure Memurai/Redis is running on **port 6379**.

```bash
python -c "import redis; print(redis.Redis(host='127.0.0.1', port=6379).ping())"
# True
```

### 3. Run Flask

```bash
python main.py
```

App: **http://127.0.0.1:5000**

On first run the app:
- Creates SQLite tables programmatically
- Seeds admin, branches, sample students/companies/drives

### 4. Run Celery (separate terminals)

**Worker** (required for background jobs):

```bash
# Windows (recommended)
start_celery_worker.bat

# or
celery -A celery_app.celery worker --loglevel=info --pool=solo -Q celery,notifications,reports,exports
```

**Beat** (optional — scheduled jobs):

```bash
start_celery_beat.bat
# or
celery -A celery_app.celery beat --loglevel=info
```

---

## Demo credentials

| Role | Email | Password |
|------|-------|----------|
| Admin | `admin@ppa.com` | `admin123` |
| Student | `john.smith@student.com` | `student123` |
| Company | `hr@technova.com` | `company123` |

Also:
- Student: `sarah.johnson@student.com` / `student123`
- Company (pending approval): `jobs@infrabuild.com` / `company123`

**Register**
- Students: `/#/register`
- Companies: `/#/register-company`

---

## Typical demo flow

1. **Admin** logs in → approve pending companies/drives if needed  
2. **Company** logs in → create a placement drive (status `Pending`)  
3. **Admin** → Drives → **Approve**  
4. **Student** → Placement Drives → **Apply Now** (eligibility enforced)  
5. **Company** → Applications → Shortlist / Select / Reject  
6. **Admin** → Background Tasks → trigger reminders or monthly report  
7. **Student** → My Applications → Export CSV  

---

## Main API endpoints

### Auth
- `POST /api/login`
- `POST /api/register` — student
- `POST /api/register/company` — company (pending approval)

### Admin
- `GET /api/dashboard-stats`
- `GET|POST /api/companies`, `PUT|DELETE /api/companies/<id>`
- `GET /api/students`, `PUT|DELETE /api/students/<id>`
- `GET|POST /api/branches`, `DELETE /api/branches/<id>`
- `GET /api/search?q=&type=`

### Placement drives
- `GET /api/drives` — role-filtered
- `POST /api/drives` — company (requires approved company)
- `PUT|DELETE /api/drives/<id>`

### Applications
- `GET /api/applications`
- `POST /api/applications` — body: `{ "drive_id": N }`
- `PUT /api/applications/<id>` — status updates
- `DELETE /api/applications/<id>` — withdraw (student, while `Applied`)

### Dashboards & jobs
- `GET /api/company/dashboard`
- `GET /api/student/dashboard`, `GET /api/student/me`
- `POST /api/student/export-csv`
- `POST /api/tasks/daily-reminders`
- `POST /api/tasks/monthly-reports`
- `GET /api/tasks/status`

Auth header for protected routes:

```http
Authentication-Token: <token from login>
```

---

## Database models (overview)

- **User** / **Role** — unified auth (admin, company, student)
- **Company** — profile, HR contact, website, approval, blacklist
- **Student** — CGPA, branch, graduation year, resume field (extensible)
- **Branch** — academic branches
- **PlacementDrive** — job details, eligibility, deadline, status
- **Application** — student ↔ drive, status, unique per student+drive
- **ApplicationHistory** / **SystemSettings** — audit / config (extensible)

Database file: `instance/ppa.sqlite3` (created by SQLAlchemy `db.create_all()`).  
Do **not** create tables manually in DB Browser.

To reset demo data: stop the app, delete `instance/ppa.sqlite3`, restart `python main.py`.

---

## Background jobs (Celery)

| Job | When | Purpose |
|-----|------|---------|
| Daily deadline reminders | 08:00 UTC (beat) or manual | Remind eligible students of drives due tomorrow |
| Monthly admin report | 1st of month 09:00 UTC or manual | HTML placement activity summary for admin |
| CSV export | Student-triggered | Application history export + console alert |

Emails are **simulated to the worker console** for local demos (no SMTP required). Wire real SMTP for production.

---

## Caching

- Prefer **RedisCache** when Redis/Memurai is available
- Falls back to **SimpleCache** if Redis is down
- Cached: admin dashboard stats (~5 min), branches (~1 hour)
- Cache invalidated on relevant writes

---

## Security notes

- Role-based access on API (`@auth_token_required`, `@roles_required`)
- Vue Router guards for client-side route protection
- Passwords hashed with **Argon2**
- Token auth via `Authentication-Token` header

For production: change `SECRET_KEY` / password salt, disable debug, use HTTPS, and configure real mail.

---

## Troubleshooting

| Issue | Fix |
|-------|-----|
| `No module named 'flask'` | Activate `.venv` or run `.venv\Scripts\python.exe main.py` |
| `No module named 'pkg_resources'` | `pip install "setuptools>=70,<81"` |
| Blank UI | Hard refresh (Ctrl+F5); check browser console for JS errors |
| Celery tasks stuck | Worker must listen to queues: `celery,notifications,reports,exports` |
| Redis errors | Start Memurai; app still runs with SimpleCache for non-job features |
| Schema errors after pull | Delete `instance/ppa.sqlite3` and restart to recreate |

---

## Development notes

- Frontend is a **hash-mode SPA** (`/#/admin`, `/#/student`, …)
- Only `templates/index.html` uses Jinja2; UI is Vue components in `static/js/app.js`
- Windows Celery needs `--pool=solo`

---

## License

Educational project. Follow your institution’s submission and license rules.
