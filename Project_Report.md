# Placement Portal Application (PPA) — Project Report

## 1. Introduction

Institutes often manage campus recruitment using spreadsheets, emails, and ad-hoc coordination. This makes company approvals, placement drives, student registration, and application tracking hard to control and audit.

The **Placement Portal Application (PPA)** is a web application that centralizes these workflows. It provides **role-based access** for three types of users:

- **Admin** — Institute placement cell (pre-seeded superuser)
- **Company** — Organizations that create placement drives and recruit students
- **Student** — Candidates who browse drives, apply, and track status

The system supports placement drive lifecycle management, eligibility validation, application status updates, Redis-backed caching, and Celery background jobs (deadline reminders, monthly reports, CSV export).

---

## 2. Objectives

- Provide a centralized platform for campus placement operations
- Enforce role-based access for Admin, Company, and Student
- Allow companies to register and create **placement drives** after admin approval
- Allow students to view approved drives, apply with eligibility checks, and track history
- Enable admin oversight of companies, students, drives, and applications
- Automate daily deadline reminders and monthly activity reports via Celery + Redis
- Support asynchronous export of student application history as CSV
- Use only the mandated stack: Flask, Vue.js, Bootstrap, SQLite, Redis, Celery

---

## 3. Technology Stack

| Layer | Technology |
|-------|------------|
| **Backend Framework** | Flask 2.3.3 (Python) |
| **Frontend Framework** | Vue.js 3 (SPA via CDN) |
| **Routing** | Vue Router 4 (hash-based) |
| **UI Framework** | Bootstrap 5.3, Font Awesome 6.4 |
| **Database** | SQLite + SQLAlchemy ORM (created programmatically) |
| **Authentication** | Flask-Security-Too 5.3.0 (token-based) |
| **Password Hashing** | Argon2-CFFI |
| **Background Tasks** | Celery 5.3.1 + Redis broker |
| **Caching** | Flask-Caching (RedisCache preferred; SimpleCache fallback) |
| **Email (local demo)** | Simulated console output via Celery tasks |
| **Production Server (optional)** | Gunicorn |

**Note:** Jinja2 is used only for the SPA entry template (`templates/index.html`). Application UI is implemented in Vue components, not server-rendered Jinja pages.

---

## 4. System Architecture

The application follows an **API + SPA** architecture:

```
┌──────────────────────────────────────────────────┐
│              FRONTEND (Vue.js 3 SPA)             │
│  Login · Student Register · Company Register     │
│  Admin / Company / Student Dashboards            │
│  Vue Router + auth guards · localStorage token   │
└────────────────────────┬─────────────────────────┘
                         │  REST (Fetch API)
                         ▼
┌──────────────────────────────────────────────────┐
│              BACKEND (Flask REST API)            │
│  Blueprint: /api/*                               │
│  Token auth + @roles_required                    │
│  Cache: Redis / SimpleCache                      │
└────────────┬─────────────────────┬───────────────┘
             │                     │
             ▼                     ▼
     ┌──────────────┐      ┌──────────────────────┐
     │  SQLite DB   │      │  Celery + Redis       │
     │  SQLAlchemy  │      │  queues: celery,      │
     │  models      │      │  notifications,       │
     │              │      │  reports, exports     │
     └──────────────┘      └──────────────────────┘
```

**Typical flow**

1. User logs in → receives auth token → stored in `localStorage`
2. Vue sends `Authentication-Token` on subsequent API calls
3. Flask validates token and role, returns JSON
4. Long-running work (reminders, reports, CSV) is queued to Celery via Redis

---

## 5. Database Design

Tables are created with SQLAlchemy `db.create_all()` on application start. Manual DB creation is not required.

| Model | Purpose | Key fields |
|-------|---------|------------|
| **User** | Unified authentication | id, email, password (hashed), name, active, fs_uniquifier |
| **Role** | RBAC roles | id, name (`admin` / `company` / `student`), description |
| **roles_users** | User ↔ Role M2M | user_id, role_id |
| **Branch** | Academic branches | id, name, description |
| **Company** | Company profile | user_id, industry, years_active, hr_contact, website, description, approved, blacklisted |
| **Student** | Student profile | user_id, phone, address, dob, cgpa, branch, graduation_year, resume_filename, blacklisted |
| **PlacementDrive** | Recruitment drive | company_id, job_title, job_description, eligibility_branch, eligibility_cgpa, eligibility_year, application_deadline, status, location, package, created_at |
| **Application** | Student application to a drive | student_id, drive_id, applied_on, status, notes; unique(student_id, drive_id) |
| **ApplicationHistory** | Audit trail (extensible) | application_id, changed_by_user_id, change_type, old/new values, timestamp |
| **SystemSettings** | Key-value config (extensible) | key, value, description, updated_at |

### Relationships

- User ↔ Role: Many-to-Many  
- User → Company / Student: One-to-One  
- Company → PlacementDrive: One-to-Many  
- PlacementDrive → Application: One-to-Many  
- Student → Application: One-to-Many  

### Status values

| Entity | Status values |
|--------|----------------|
| **PlacementDrive** | `Pending`, `Approved`, `Closed` |
| **Application** | `Applied`, `Shortlisted`, `Selected`, `Rejected` |

### Pre-seeded data (on first run)

- Roles: admin, company, student  
- Admin: `admin@ppa.com` / `admin123`  
- Branches: Computer Science, Electronics, Mechanical, Civil, IT, Electrical  
- Sample students (e.g. John Smith, Sarah Johnson)  
- Sample companies (TechNova approved, Global Systems approved, InfraBuild pending)  
- Sample placement drives (mix of Approved and Pending)

---

## 6. API Endpoints

### Authentication

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/api/login` | Login; returns token, role, name |
| POST | `/api/register` | Student self-registration |
| POST | `/api/register/company` | Company self-registration (pending approval) |

### Admin

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/api/dashboard-stats` | Counts: companies, students, drives, applications, pending items |
| GET/POST | `/api/companies` | List / admin-add companies |
| PUT/DELETE | `/api/companies/<id>` | Update / deactivate-blacklist company |
| GET | `/api/students` | List students |
| PUT/DELETE | `/api/students/<id>` | Update / deactivate student |
| GET/POST | `/api/branches` | List / add branches |
| DELETE | `/api/branches/<id>` | Delete branch |
| GET | `/api/search` | Search companies, students, drives |

### Placement drives

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/api/drives` | Role-filtered list (admin all; company own; student approved/closed) |
| POST | `/api/drives` | Company creates drive (company must be approved) → status `Pending` |
| PUT | `/api/drives/<id>` | Admin approve/close; company edit/close |
| DELETE | `/api/drives/<id>` | Delete drive (and related applications) |

### Applications

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/api/applications` | Role-filtered applications |
| POST | `/api/applications` | Student applies with `{ "drive_id": N }` |
| PUT | `/api/applications/<id>` | Update status (company/admin) |
| DELETE | `/api/applications/<id>` | Withdraw (student, only while `Applied`) |

### Dashboards & jobs

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/api/company/dashboard` | Company profile stats + drives summary |
| GET | `/api/student/dashboard` | Student application stats |
| GET | `/api/student/me` | Student profile |
| POST | `/api/student/export-csv` | Queue CSV export (Celery) or sync fallback |
| POST | `/api/tasks/daily-reminders` | Manual trigger: deadline reminders |
| POST | `/api/tasks/monthly-reports` | Manual trigger: monthly admin HTML report |
| GET | `/api/tasks/status` | Redis / task queue health |

**Protected routes** require header:

```http
Authentication-Token: <token>
```

### Application rules (backend)

- Student may apply only to drives with status **Approved**  
- Deadline must not be past  
- Eligibility: branch (or All), minimum CGPA, optional graduation year  
- Duplicate applications to the same drive are rejected (unique constraint + API check)  
- Blacklisted students/companies cannot participate  

---

## 7. Frontend Components

The UI is a Vue.js 3 SPA (`static/js/app.js`) with hash routing (`static/js/router.js`).

### 7.1 Login

- Email / password form  
- Redirect by role: `/admin`, `/company`, `/student`  
- Token, role, name stored in `localStorage`  
- Links to student and company registration  

### 7.2 Student registration

- Name, email, password, phone, CGPA, branch, graduation year, address  
- HTML5 required fields + API error handling  

### 7.3 Company registration

- Company name, HR email, password, industry, HR contact, website, years active, description  
- Account created with `approved=false` until admin approves  

### 7.4 Admin dashboard

- **Stats:** companies, students, drives, pending drives  
- **Companies:** search, approve/unapprove, blacklist  
- **Drives:** search, approve / reject (close) / close approved drives  
- **Students:** search, deactivate  
- **Applications:** full list with status badges  
- **Branches:** add branches  
- **Background tasks:** trigger reminders, monthly report, check Redis status  

### 7.5 Company dashboard

- Stats: total / approved / pending drives, total applicants  
- **My drives** list with applicant counts  
- **Create drive** form (title, description, eligibility, deadline, package, location)  
- **Applications** with shortlist / select / reject  

### 7.6 Student dashboard

- Stats: open drives, active applications, selected offers, profile snapshot  
- **Placement drives:** search, branch filter, “eligible only”, apply  
- **My applications:** history, withdraw, CSV export  
- **Profile:** edit CGPA, branch, year, contact details  

---

## 8. Authentication & Authorization

| Aspect | Implementation |
|--------|----------------|
| Mechanism | Token-based (Flask-Security-Too) |
| Header | `Authentication-Token` |
| Password hash | Argon2 |
| Roles | `admin`, `company`, `student` (unified User model) |
| Frontend guards | Vue Router `beforeEach` checks token + role |
| Backend enforcement | `@auth_token_required`, `@roles_required(...)` |
| Admin registration | **Not allowed**; single admin seeded in `main.py` |

Inactive or blacklisted accounts are blocked at login where applicable.

---

## 9. Background Tasks (Celery)

| Task | Queue | Schedule / trigger | Description |
|------|-------|--------------------|-------------|
| `daily_deadline_reminders` | notifications | **08:00 AM IST** daily (Beat) or admin manual | Approved drives with deadline **tomorrow**; eligible active students who have not applied |
| `send_deadline_reminder` | notifications | Called by daily job | Simulated email reminder (worker console) |
| `generate_monthly_admin_report` | reports | **09:00 AM IST** on 1st (Beat) or admin manual | HTML monthly report (drives, applications, selections) for admin |
| `export_applications_data` | exports | Student-triggered | Builds CSV rows as Celery result; console alert; UI polls and downloads |
| `send_email` | — | Utility | Generic simulated mail |

**Timezone:** `Asia/Kolkata` (IST) in `celery_app.py`  
**Broker / backend:** Redis `redis://127.0.0.1:6379/0`  
**Worker (Windows):** `--pool=solo` and queues  
`celery,notifications,reports,exports`

**CSV async path:** `POST /api/student/export-csv` → queue → worker result in Redis → `GET /api/tasks/result/<task_id>` → browser download.

For local demos, email content is printed in the Celery worker console. Production would attach SMTP or a chat webhook. After system clock changes for demos, delete `celerybeat-schedule*` and restart Beat.

---

## 10. Caching

| Item | Behaviour |
|------|-----------|
| Preferred backend | RedisCache when Memurai/Redis is reachable |
| Fallback | SimpleCache if Redis is unavailable |
| Cached data | Admin dashboard stats (~5 min), branch list (~1 hour) |
| Invalidation | Cache keys cleared on company/drive/student/branch writes |

This improves admin dashboard and branch list responsiveness under repeated reads.

---

## 11. Project Structure

```
Placement_Portal_App/
├── main.py                   # Flask app, Redis cache setup, seed data, SPA routes
├── celery_app.py             # Celery app, queues, beat schedule
├── requirements.txt
├── README.md
├── Project_Report.md
├── start_celery_worker.bat
├── start_celery_beat.bat
├── backend/
│   ├── models.py             # SQLAlchemy models
│   ├── api.py                # REST API Blueprint
│   ├── tasks.py              # Celery tasks
│   ├── workers.py
│   └── config.py
├── static/
│   ├── css/style.css
│   └── js/
│       ├── app.js            # Vue components
│       └── router.js         # Routes + guards
├── templates/
│   └── index.html            # SPA shell (CDN Vue/Bootstrap)
└── instance/
    └── ppa.sqlite3           # Auto-created SQLite database
```

---

## 12. How to Run (local demo)

1. Create venv and install: `pip install -r requirements.txt`  
2. Start **Memurai/Redis** on `127.0.0.1:6379`  
3. Start Flask: `python main.py`  
4. Start Celery worker:  
   `celery -A celery_app.celery worker --loglevel=info --pool=solo -Q celery,notifications,reports,exports`  
   (or `start_celery_worker.bat`)  
5. Optional Beat: `celery -A celery_app.celery beat --loglevel=info`  
6. Open **http://127.0.0.1:5000**

### Demo credentials

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@ppa.com | admin123 |
| Student | john.smith@student.com | student123 |
| Company | hr@technova.com | company123 |

### Suggested demo script

1. Admin login → review Companies / Drives  
2. Company login → create a new drive  
3. Admin → approve the drive  
4. Student → filter drives → Apply  
5. Company → shortlist / select  
6. Student → export CSV; Admin → trigger background tasks  

---

## 13. Security & Validation

- Passwords never stored in plain text (Argon2)  
- API authorization checked on every protected endpoint  
- Frontend route guards prevent casual UI access (backend remains source of truth)  
- Form validation on client (required fields, types) and server (required JSON fields, eligibility, duplicates)  
- SQL injection mitigated via SQLAlchemy ORM  

**Production recommendations:** strong `SECRET_KEY`, HTTPS, real SMTP, disable Flask debug, restrict CORS if split hosting.

---

## 14. Limitations & future work

| Area | Current state | Possible extension |
|------|---------------|--------------------|
| Email / SMS / GChat | Simulated in Celery logs | Real SMTP or Google Chat webhooks |
| Resume upload | Field reserved on Student | File upload + download |
| Interview scheduling | Not fully implemented | Slots + calendar UI |
| Monthly report | HTML file + console mail | PDF + real email to admin |
| Charts | Not included | Chart.js on admin dashboard |
| Deploy | Local only | Gunicorn + reverse proxy |

---

## 15. Conclusion

The Placement Portal Application delivers a complete baseline for campus recruitment management:

- Role-based Admin, Company, and Student portals  
- Placement drives with admin approval and eligibility-aware applications  
- Token authentication, SQLite models created programmatically  
- Redis caching and Celery batch jobs for reminders, reports, and CSV export  
- Vue.js SPA with Bootstrap for a unified responsive UI  

The modular Flask + Vue design supports further enhancements (resume handling, real notifications, deployment) without changing the core architecture.

---

*Educational project — follow institutional guidelines for submission and evaluation.*
