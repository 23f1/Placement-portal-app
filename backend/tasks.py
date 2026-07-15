# Placement Portal - Celery background tasks

from celery_app import app as celery
from datetime import datetime, date, timedelta
import csv
import os
import tempfile
import logging

logger = logging.getLogger(__name__)


def _get_flask_app():
    """Lazy import Flask app for DB access inside tasks."""
    from main import app
    return app


@celery.task(name='backend.tasks.send_deadline_reminder')
def send_deadline_reminder(student_email, student_name, company_name, drive_title, deadline):
    """Send application deadline reminder (simulated email)."""
    try:
        subject = f"Application Deadline Reminder - {drive_title}"
        message = f"""
Dear {student_name},

Reminder: The application deadline for "{drive_title}" at {company_name} is on {deadline}.

Please apply before the deadline on the Placement Portal.

Best regards,
Placement Portal Team
"""
        print(f"EMAIL SENT TO: {student_email}")
        print(f"Subject: {subject}")
        print(f"Message: {message}")
        return f"Reminder sent to {student_email}"
    except Exception as e:
        logger.error(f"Error sending reminder: {str(e)}")
        return f"Failed to send reminder: {str(e)}"


@celery.task(name='backend.tasks.daily_deadline_reminders')
def daily_deadline_reminders():
    """Remind students about drives with deadline tomorrow."""
    app = _get_flask_app()
    with app.app_context():
        from backend.models import PlacementDrive, Student, Application

        tomorrow = date.today() + timedelta(days=1)
        drives = PlacementDrive.query.filter(
            PlacementDrive.status == 'Approved',
            PlacementDrive.application_deadline == tomorrow
        ).all()

        reminder_count = 0
        for drive in drives:
            # Eligible students who have not applied yet
            students = Student.query.all()
            applied_ids = {
                a.student_id for a in Application.query.filter_by(drive_id=drive.id).all()
            }
            for student in students:
                if student.id in applied_ids or student.blacklisted:
                    continue
                if not student.user or not student.user.active:
                    continue
                # Basic eligibility
                branch_ok = (
                    not drive.eligibility_branch
                    or drive.eligibility_branch == 'All'
                    or (student.branch and student.branch.lower() == drive.eligibility_branch.lower())
                )
                cgpa_ok = (student.cgpa or 0) >= (drive.eligibility_cgpa or 0)
                if not (branch_ok and cgpa_ok):
                    continue

                send_deadline_reminder.delay(
                    student_email=student.user.email,
                    student_name=student.user.name,
                    company_name=drive.company.user.name if drive.company else 'Company',
                    drive_title=drive.job_title,
                    deadline=str(drive.application_deadline)
                )
                reminder_count += 1

        msg = f"Queued {reminder_count} deadline reminders for {tomorrow}"
        print(msg)
        return msg


@celery.task(name='backend.tasks.export_applications_data')
def export_applications_data(student_id, student_email):
    """Export student application history to CSV (async)."""
    app = _get_flask_app()
    with app.app_context():
        from backend.models import Student, Application

        student = Student.query.get(student_id)
        if not student:
            return "Student not found"

        applications = Application.query.filter_by(
            student_id=student_id
        ).order_by(Application.applied_on.desc()).all()

        csv_filename = f"applications_{student.id}_{date.today()}.csv"
        csv_path = os.path.join(tempfile.gettempdir(), csv_filename)

        with open(csv_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow([
                'Student ID', 'Student Name', 'Company Name', 'Drive Title',
                'Application Status', 'Application Date', 'Deadline'
            ])
            for a in applications:
                writer.writerow([
                    student.id,
                    student.user.name,
                    a.drive.company.user.name if a.drive and a.drive.company else 'N/A',
                    a.drive.job_title if a.drive else 'N/A',
                    a.status,
                    a.applied_on.strftime('%Y-%m-%d %H:%M') if a.applied_on else '',
                    a.drive.application_deadline.isoformat() if a.drive and a.drive.application_deadline else '',
                ])

        print(f"CSV EXPORT COMPLETE: {csv_path}")
        print(f"Email notification sent to: {student_email}")
        print(f"Records exported: {len(applications)}")
        print(f"ALERT: Export ready for {student_email} — {len(applications)} applications")

        return f"Export completed - {len(applications)} records for {student_email} at {csv_path}"


@celery.task(name='backend.tasks.generate_monthly_admin_report')
def generate_monthly_admin_report():
    """Monthly HTML placement activity report for admin."""
    app = _get_flask_app()
    with app.app_context():
        from backend.models import PlacementDrive, Application, Student, Company, User

        today = date.today()
        first_this = today.replace(day=1)
        last_month_end = first_this - timedelta(days=1)
        last_month_start = last_month_end.replace(day=1)

        drives = PlacementDrive.query.filter(
            PlacementDrive.created_at >= datetime.combine(last_month_start, datetime.min.time()),
            PlacementDrive.created_at <= datetime.combine(last_month_end, datetime.max.time())
        ).all()

        apps = Application.query.filter(
            Application.applied_on >= datetime.combine(last_month_start, datetime.min.time()),
            Application.applied_on <= datetime.combine(last_month_end, datetime.max.time())
        ).all()

        selected = sum(1 for a in apps if a.status == 'Selected')
        period = last_month_start.strftime('%B %Y')

        html = f"""
<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><title>Monthly Placement Report</title></head>
<body style="font-family: Arial, sans-serif; padding: 20px;">
  <h2>Monthly Placement Activity Report</h2>
  <p><strong>Period:</strong> {period}</p>
  <ul>
    <li>Drives created: {len(drives)}</li>
    <li>Applications received: {len(apps)}</li>
    <li>Students selected: {selected}</li>
    <li>Total companies (all time): {Company.query.count()}</li>
    <li>Total students (all time): {Student.query.count()}</li>
  </ul>
  <h3>Drives in period</h3>
  <table border="1" cellpadding="6" cellspacing="0">
    <tr><th>Title</th><th>Company</th><th>Status</th><th>Deadline</th></tr>
    {''.join(
        f"<tr><td>{d.job_title}</td><td>{d.company.user.name if d.company else 'N/A'}</td>"
        f"<td>{d.status}</td><td>{d.application_deadline}</td></tr>"
        for d in drives
    ) or '<tr><td colspan="4">No drives</td></tr>'}
  </table>
  <p style="color:#666;margin-top:24px;">Generated by Placement Portal on {today.isoformat()}</p>
</body>
</html>
"""
        report_path = os.path.join(
            tempfile.gettempdir(),
            f"admin_report_{last_month_start.strftime('%Y_%m')}.html"
        )
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(html)

        admin = User.query.filter(User.email == 'admin@ppa.com').first()
        admin_email = admin.email if admin else 'admin@ppa.com'
        print(f"MONTHLY HTML REPORT: {report_path}")
        print(f"EMAIL TO ADMIN: {admin_email}")
        print(f"Period {period}: drives={len(drives)} apps={len(apps)} selected={selected}")

        return f"Report for {period} sent to {admin_email}"


@celery.task(name='backend.tasks.monthly_reports_for_all_companies')
def monthly_reports_for_all_companies():
    """Also generate institute-level monthly report (admin)."""
    return generate_monthly_admin_report()


@celery.task(name='backend.tasks.generate_monthly_company_report')
def generate_monthly_company_report(company_id):
    """Per-company monthly summary (optional helper)."""
    app = _get_flask_app()
    with app.app_context():
        from backend.models import Company, Application, PlacementDrive

        company = Company.query.get(company_id)
        if not company:
            return "Company not found"

        today = date.today()
        first_this = today.replace(day=1)
        last_month_end = first_this - timedelta(days=1)
        last_month_start = last_month_end.replace(day=1)

        drive_ids = [d.id for d in company.drives]
        apps = Application.query.filter(
            Application.drive_id.in_(drive_ids or [-1]),
            Application.applied_on >= datetime.combine(last_month_start, datetime.min.time()),
            Application.applied_on <= datetime.combine(last_month_end, datetime.max.time())
        ).all() if drive_ids else []

        msg = (
            f"Company {company.user.name}: {len(apps)} applications in "
            f"{last_month_start.strftime('%B %Y')}"
        )
        print(msg)
        return msg


@celery.task(name='backend.tasks.send_email')
def send_email(to_email, subject, message, attachment_path=None):
    print(f"EMAIL TO: {to_email}")
    print(f"SUBJECT: {subject}")
    print(f"BODY: {message}")
    if attachment_path:
        print(f"ATTACHMENT: {attachment_path}")
    return f"Email sent to {to_email}"
