from flask import Blueprint, request, jsonify, current_app
from flask_security import (
    verify_password, auth_token_required, roles_required,
    current_user, hash_password
)
from backend.models import (
    db, User, Company, Student, Application, Branch, PlacementDrive
)
from datetime import datetime, date
from sqlalchemy import and_, or_

api = Blueprint('api', __name__)


def _cache():
    return current_app.extensions.get('cache')


def _clear_stats_cache():
    try:
        c = _cache()
        if c:
            c.delete('dashboard_stats')
            c.delete('branches_list')
            c.delete('approved_drives')
    except Exception as e:
        print(f"Cache clear error: {e}")


def _serialize_drive(d, student=None):
    company = d.company
    item = {
        "id": d.id,
        "company_id": d.company_id,
        "company_name": company.user.name if company and company.user else "N/A",
        "company_industry": company.industry if company else None,
        "job_title": d.job_title,
        "job_description": d.job_description,
        "eligibility_branch": d.eligibility_branch or "All",
        "eligibility_cgpa": d.eligibility_cgpa or 0.0,
        "eligibility_year": d.eligibility_year,
        "application_deadline": d.application_deadline.isoformat() if d.application_deadline else None,
        "status": d.status,
        "location": d.location,
        "package": d.package,
        "created_at": d.created_at.isoformat() if d.created_at else None,
        "applicant_count": len(d.applications) if d.applications is not None else 0,
    }
    if student:
        item["eligible"] = _is_eligible(student, d)
        existing = Application.query.filter_by(
            student_id=student.id, drive_id=d.id
        ).first()
        item["already_applied"] = existing is not None
        item["my_status"] = existing.status if existing else None
    return item


def _is_eligible(student, drive):
    """Eligibility: branch, min CGPA, graduation year."""
    branch_ok = (
        not drive.eligibility_branch
        or drive.eligibility_branch == "All"
        or (student.branch and student.branch.lower() == drive.eligibility_branch.lower())
    )
    cgpa_ok = (student.cgpa or 0) >= (drive.eligibility_cgpa or 0)
    year_ok = (
        not drive.eligibility_year
        or student.graduation_year == drive.eligibility_year
    )
    return bool(branch_ok and cgpa_ok and year_ok)


def _serialize_application(a):
    drive = a.drive
    company_name = (
        drive.company.user.name
        if drive and drive.company and drive.company.user
        else "N/A"
    )
    return {
        "id": a.id,
        "student_id": a.student_id,
        "student_name": a.student.user.name if a.student and a.student.user else "N/A",
        "student_email": a.student.user.email if a.student and a.student.user else None,
        "student_phone": a.student.phone if a.student else None,
        "student_cgpa": a.student.cgpa if a.student else None,
        "student_branch": a.student.branch if a.student else None,
        "drive_id": a.drive_id,
        "drive_title": drive.job_title if drive else "N/A",
        "company_id": drive.company_id if drive else None,
        "company_name": company_name,
        "applied_on": a.applied_on.isoformat() if a.applied_on else None,
        "status": a.status,
        "notes": a.notes,
        "deadline": drive.application_deadline.isoformat() if drive and drive.application_deadline else None,
    }


# --- AUTH ---
@api.route('/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    email = data.get('email')
    password = data.get('password')

    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({"message": "User not found"}), 404
    if not user.active:
        return jsonify({"message": "Account is deactivated"}), 403
    if not verify_password(password, user.password):
        return jsonify({"message": "Invalid password"}), 401

    role = user.roles[0].name if user.roles else "student"
    if role == "company" and user.company_profile and user.company_profile.blacklisted:
        return jsonify({"message": "Company is blacklisted"}), 403
    if role == "student" and user.student_profile and user.student_profile.blacklisted:
        return jsonify({"message": "Student is blacklisted"}), 403

    return jsonify({
        "token": user.get_auth_token(),
        "email": user.email,
        "name": user.name,
        "role": role,
        "id": user.id
    })


@api.route('/register', methods=['POST'])
def register_student():
    data = request.get_json() or {}
    email = data.get('email')
    password = data.get('password')
    name = data.get('name')

    if not email or not password or not name:
        return jsonify({"message": "Name, email and password are required"}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({"message": "Email already exists"}), 400

    try:
        user_datastore = current_app.extensions['security'].datastore
        student_role = user_datastore.find_role('student')
        new_user = user_datastore.create_user(
            email=email,
            password=hash_password(password),
            roles=[student_role],
            name=name,
            fs_uniquifier=email
        )
        db.session.commit()

        dob = None
        if data.get('dob'):
            dob = datetime.strptime(data['dob'], '%Y-%m-%d').date()

        student = Student(
            user_id=new_user.id,
            phone=data.get('phone', ''),
            address=data.get('address', ''),
            dob=dob,
            cgpa=float(data.get('cgpa') or 0),
            branch=data.get('branch', ''),
            graduation_year=int(data['graduation_year']) if data.get('graduation_year') else None
        )
        db.session.add(student)
        db.session.commit()
        _clear_stats_cache()
        return jsonify({"message": "Registration successful! Please login."}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"Registration failed: {str(e)}"}), 500


@api.route('/register/company', methods=['POST'])
def register_company():
    """Company self-registration — pending admin approval."""
    data = request.get_json() or {}
    required = ['name', 'email', 'password', 'industry']
    for field in required:
        if not data.get(field):
            return jsonify({"message": f"{field} is required"}), 400

    if User.query.filter_by(email=data['email']).first():
        return jsonify({"message": "Email already exists"}), 400

    try:
        user_datastore = current_app.extensions['security'].datastore
        company_role = user_datastore.find_role('company')
        new_user = user_datastore.create_user(
            email=data['email'],
            password=hash_password(data['password']),
            name=data['name'],
            roles=[company_role],
            fs_uniquifier=data['email']
        )
        db.session.commit()

        company = Company(
            user_id=new_user.id,
            industry=data['industry'],
            years_active=int(data.get('years_active') or 0),
            hr_contact=data.get('hr_contact', ''),
            website=data.get('website', ''),
            description=data.get('description', ''),
            approved=False
        )
        db.session.add(company)
        db.session.commit()
        _clear_stats_cache()
        return jsonify({
            "message": "Company registered. Awaiting admin approval before creating drives."
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"Registration failed: {str(e)}"}), 500


# --- ADMIN STATS ---
@api.route('/dashboard-stats', methods=['GET'])
@auth_token_required
@roles_required('admin')
def admin_stats():
    try:
        c = _cache()
        if c:
            stats = c.get('dashboard_stats')
            if stats:
                return jsonify(stats)
    except Exception as e:
        print(f"Cache error: {e}")

    stats = {
        "companies": Company.query.count(),
        "students": Student.query.count(),
        "drives": PlacementDrive.query.count(),
        "applications": Application.query.count(),
        "pending_companies": Company.query.filter_by(approved=False, blacklisted=False).count(),
        "pending_drives": PlacementDrive.query.filter_by(status='Pending').count(),
        "approved_drives": PlacementDrive.query.filter_by(status='Approved').count(),
    }
    try:
        c = _cache()
        if c:
            c.set('dashboard_stats', stats, timeout=300)
    except Exception as e:
        print(f"Cache set error: {e}")
    return jsonify(stats)


# --- COMPANIES ---
@api.route('/companies', methods=['GET'])
@auth_token_required
def get_companies():
    search = request.args.get('search', '')
    industry = request.args.get('industry', '')
    approved_only = request.args.get('approved')

    query = Company.query.join(User)
    if search:
        query = query.filter(
            or_(User.name.contains(search), Company.industry.contains(search))
        )
    if industry:
        query = query.filter(Company.industry.contains(industry))
    if approved_only == '1':
        query = query.filter(Company.approved == True, Company.blacklisted == False)

    output = []
    for c in query.all():
        output.append({
            "id": c.id,
            "name": c.user.name,
            "email": c.user.email,
            "industry": c.industry,
            "years_active": c.years_active,
            "hr_contact": c.hr_contact,
            "website": c.website,
            "description": c.description,
            "approved": c.approved,
            "blacklisted": c.blacklisted,
            "active": c.user.active,
            "drive_count": len(c.drives),
        })
    return jsonify(output)


@api.route('/companies', methods=['POST'])
@auth_token_required
@roles_required('admin')
def admin_add_company():
    data = request.get_json() or {}
    required = ['name', 'email', 'password', 'industry']
    for field in required:
        if not data.get(field):
            return jsonify({"message": f"{field} is required"}), 400
    if User.query.filter_by(email=data['email']).first():
        return jsonify({"message": "Email already exists"}), 400

    try:
        user_datastore = current_app.extensions['security'].datastore
        company_role = user_datastore.find_role('company')
        new_user = user_datastore.create_user(
            email=data['email'],
            password=hash_password(data['password']),
            name=data['name'],
            roles=[company_role],
            fs_uniquifier=data['email']
        )
        db.session.commit()
        company = Company(
            user_id=new_user.id,
            industry=data['industry'],
            years_active=int(data.get('years_active') or 0),
            hr_contact=data.get('hr_contact', ''),
            website=data.get('website', ''),
            description=data.get('description', ''),
            approved=bool(data.get('approved', True))
        )
        db.session.add(company)
        db.session.commit()
        _clear_stats_cache()
        return jsonify({"message": "Company added successfully"}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"Error: {str(e)}"}), 500


@api.route('/companies/<int:company_id>', methods=['PUT'])
@auth_token_required
def update_company(company_id):
    company = Company.query.get_or_404(company_id)
    data = request.get_json() or {}

    is_admin = current_user.has_role('admin')
    is_owner = (
        current_user.has_role('company')
        and company.user_id == current_user.id
    )
    if not (is_admin or is_owner):
        return jsonify({"message": "Unauthorized"}), 403

    try:
        if is_admin:
            if 'name' in data:
                company.user.name = data['name']
            if 'email' in data:
                if User.query.filter(
                    and_(User.email == data['email'], User.id != company.user.id)
                ).first():
                    return jsonify({"message": "Email already exists"}), 400
                company.user.email = data['email']
            if 'approved' in data:
                company.approved = bool(data['approved'])
            if 'blacklisted' in data:
                company.blacklisted = bool(data['blacklisted'])
            if 'active' in data:
                company.user.active = bool(data['active'])

        for field in ('industry', 'hr_contact', 'website', 'description'):
            if field in data:
                setattr(company, field, data[field])
        if 'years_active' in data:
            company.years_active = int(data['years_active'])

        db.session.commit()
        _clear_stats_cache()
        return jsonify({"message": "Company updated successfully"})
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"Error: {str(e)}"}), 500


@api.route('/companies/<int:company_id>', methods=['DELETE'])
@auth_token_required
@roles_required('admin')
def delete_company(company_id):
    company = Company.query.get_or_404(company_id)
    try:
        company.user.active = False
        company.blacklisted = True
        db.session.commit()
        _clear_stats_cache()
        return jsonify({"message": "Company deactivated successfully"})
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"Error: {str(e)}"}), 500


# --- STUDENTS ---
@api.route('/students', methods=['GET'])
@auth_token_required
@roles_required('admin')
def get_students():
    search = request.args.get('search', '')
    query = Student.query.join(User)
    if search:
        query = query.filter(
            or_(User.name.contains(search), User.email.contains(search))
        )
    output = []
    for s in query.all():
        output.append({
            "id": s.id,
            "user_id": s.user_id,
            "name": s.user.name,
            "email": s.user.email,
            "phone": s.phone,
            "address": s.address,
            "dob": s.dob.isoformat() if s.dob else None,
            "cgpa": s.cgpa,
            "branch": s.branch,
            "graduation_year": s.graduation_year,
            "blacklisted": s.blacklisted,
            "active": s.user.active,
            "total_applications": len(s.applications),
        })
    return jsonify(output)


@api.route('/students/<int:student_id>', methods=['PUT'])
@auth_token_required
def update_student(student_id):
    student = Student.query.get_or_404(student_id)
    is_admin = current_user.has_role('admin')
    is_owner = (
        current_user.has_role('student')
        and student.user_id == current_user.id
    )
    if not (is_admin or is_owner):
        return jsonify({"message": "Unauthorized"}), 403

    data = request.get_json() or {}
    try:
        if 'name' in data:
            student.user.name = data['name']
        if 'phone' in data:
            student.phone = data['phone']
        if 'address' in data:
            student.address = data['address']
        if 'dob' in data and data['dob']:
            student.dob = datetime.strptime(data['dob'], '%Y-%m-%d').date()
        if 'cgpa' in data:
            student.cgpa = float(data['cgpa'])
        if 'branch' in data:
            student.branch = data['branch']
        if 'graduation_year' in data and data['graduation_year']:
            student.graduation_year = int(data['graduation_year'])
        if is_admin:
            if 'blacklisted' in data:
                student.blacklisted = bool(data['blacklisted'])
            if 'active' in data:
                student.user.active = bool(data['active'])
        db.session.commit()
        return jsonify({"message": "Profile updated successfully"})
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"Error: {str(e)}"}), 500


@api.route('/students/<int:student_id>', methods=['DELETE'])
@auth_token_required
@roles_required('admin')
def delete_student(student_id):
    student = Student.query.get_or_404(student_id)
    try:
        student.user.active = False
        student.blacklisted = True
        db.session.commit()
        _clear_stats_cache()
        return jsonify({"message": "Student deactivated successfully"})
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"Error: {str(e)}"}), 500


@api.route('/student/me', methods=['GET'])
@auth_token_required
@roles_required('student')
def student_me():
    student = Student.query.filter_by(user_id=current_user.id).first()
    if not student:
        return jsonify({"message": "Student profile not found"}), 404
    return jsonify({
        "id": student.id,
        "name": student.user.name,
        "email": student.user.email,
        "phone": student.phone,
        "address": student.address,
        "dob": student.dob.isoformat() if student.dob else None,
        "cgpa": student.cgpa,
        "branch": student.branch,
        "graduation_year": student.graduation_year,
        "resume_filename": student.resume_filename,
    })


# --- BRANCHES ---
@api.route('/branches', methods=['GET'])
def get_branches():
    try:
        c = _cache()
        if c:
            cached = c.get('branches_list')
            if cached:
                return jsonify(cached)
    except Exception as e:
        print(f"Cache error: {e}")

    output = [
        {"id": b.id, "name": b.name, "description": b.description}
        for b in Branch.query.all()
    ]
    try:
        c = _cache()
        if c:
            c.set('branches_list', output, timeout=3600)
    except Exception as e:
        print(f"Cache set error: {e}")
    return jsonify(output)


@api.route('/branches', methods=['POST'])
@auth_token_required
@roles_required('admin')
def add_branch():
    data = request.get_json() or {}
    if not data.get('name'):
        return jsonify({"message": "Branch name is required"}), 400
    if Branch.query.filter_by(name=data['name']).first():
        return jsonify({"message": "Branch already exists"}), 400
    try:
        b = Branch(name=data['name'], description=data.get('description', ''))
        db.session.add(b)
        db.session.commit()
        _clear_stats_cache()
        return jsonify({"message": "Branch added successfully"}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"Error: {str(e)}"}), 500


@api.route('/branches/<int:branch_id>', methods=['DELETE'])
@auth_token_required
@roles_required('admin')
def delete_branch(branch_id):
    branch = Branch.query.get_or_404(branch_id)
    try:
        db.session.delete(branch)
        db.session.commit()
        _clear_stats_cache()
        return jsonify({"message": "Branch deleted successfully"})
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"Error: {str(e)}"}), 500


# --- PLACEMENT DRIVES ---
@api.route('/drives', methods=['GET'])
@auth_token_required
def get_drives():
    status = request.args.get('status', '')
    search = request.args.get('search', '')
    branch = request.args.get('branch', '')

    query = PlacementDrive.query

    if current_user.has_role('company'):
        company = Company.query.filter_by(user_id=current_user.id).first()
        if not company:
            return jsonify({"message": "Company profile not found"}), 404
        query = query.filter_by(company_id=company.id)
    elif current_user.has_role('student'):
        # Students only see approved drives that are not closed past logic;
        # Closed still visible as history if needed — show Approved only
        query = query.filter(PlacementDrive.status.in_(['Approved', 'Closed']))
    # admin sees all

    if status:
        query = query.filter_by(status=status)
    if search:
        query = query.filter(
            or_(
                PlacementDrive.job_title.contains(search),
                PlacementDrive.job_description.contains(search)
            )
        )
    if branch:
        query = query.filter(
            or_(
                PlacementDrive.eligibility_branch == branch,
                PlacementDrive.eligibility_branch == 'All'
            )
        )

    student = None
    if current_user.has_role('student'):
        student = Student.query.filter_by(user_id=current_user.id).first()

    drives = query.order_by(PlacementDrive.created_at.desc()).all()
    return jsonify([_serialize_drive(d, student) for d in drives])


@api.route('/drives', methods=['POST'])
@auth_token_required
@roles_required('company')
def create_drive():
    company = Company.query.filter_by(user_id=current_user.id).first()
    if not company:
        return jsonify({"message": "Company profile not found"}), 404
    if not company.approved or company.blacklisted:
        return jsonify({"message": "Company must be approved to create drives"}), 403

    data = request.get_json() or {}
    if not data.get('job_title') or not data.get('application_deadline'):
        return jsonify({"message": "job_title and application_deadline are required"}), 400

    try:
        deadline = datetime.strptime(data['application_deadline'], '%Y-%m-%d').date()
        drive = PlacementDrive(
            company_id=company.id,
            job_title=data['job_title'],
            job_description=data.get('job_description', ''),
            eligibility_branch=data.get('eligibility_branch') or 'All',
            eligibility_cgpa=float(data.get('eligibility_cgpa') or 0),
            eligibility_year=int(data['eligibility_year']) if data.get('eligibility_year') else None,
            application_deadline=deadline,
            status='Pending',
            location=data.get('location', ''),
            package=data.get('package', ''),
        )
        db.session.add(drive)
        db.session.commit()
        _clear_stats_cache()
        return jsonify({
            "message": "Placement drive created. Awaiting admin approval.",
            "id": drive.id
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"Error: {str(e)}"}), 500


@api.route('/drives/<int:drive_id>', methods=['PUT'])
@auth_token_required
def update_drive(drive_id):
    drive = PlacementDrive.query.get_or_404(drive_id)
    data = request.get_json() or {}

    is_admin = current_user.has_role('admin')
    is_owner = False
    if current_user.has_role('company'):
        company = Company.query.filter_by(user_id=current_user.id).first()
        is_owner = company and drive.company_id == company.id

    if not (is_admin or is_owner):
        return jsonify({"message": "Unauthorized"}), 403

    try:
        if is_admin and 'status' in data:
            if data['status'] in ('Pending', 'Approved', 'Closed'):
                drive.status = data['status']
            else:
                return jsonify({"message": "Invalid status"}), 400

        if is_owner or is_admin:
            for field in ('job_title', 'job_description', 'eligibility_branch',
                          'location', 'package'):
                if field in data:
                    setattr(drive, field, data[field])
            if 'eligibility_cgpa' in data:
                drive.eligibility_cgpa = float(data['eligibility_cgpa'])
            if 'eligibility_year' in data:
                drive.eligibility_year = (
                    int(data['eligibility_year']) if data['eligibility_year'] else None
                )
            if 'application_deadline' in data and data['application_deadline']:
                drive.application_deadline = datetime.strptime(
                    data['application_deadline'], '%Y-%m-%d'
                ).date()
            # company can close their own approved drive
            if is_owner and data.get('status') == 'Closed':
                drive.status = 'Closed'

        db.session.commit()
        _clear_stats_cache()
        return jsonify({"message": "Drive updated successfully"})
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"Error: {str(e)}"}), 500


@api.route('/drives/<int:drive_id>', methods=['DELETE'])
@auth_token_required
def delete_drive(drive_id):
    drive = PlacementDrive.query.get_or_404(drive_id)
    is_admin = current_user.has_role('admin')
    is_owner = False
    if current_user.has_role('company'):
        company = Company.query.filter_by(user_id=current_user.id).first()
        is_owner = company and drive.company_id == company.id

    if not (is_admin or is_owner):
        return jsonify({"message": "Unauthorized"}), 403

    try:
        Application.query.filter_by(drive_id=drive.id).delete()
        db.session.delete(drive)
        db.session.commit()
        _clear_stats_cache()
        return jsonify({"message": "Drive deleted successfully"})
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"Error: {str(e)}"}), 500


# --- APPLICATIONS ---
@api.route('/applications', methods=['GET'])
@auth_token_required
def get_applications():
    status = request.args.get('status', '')
    drive_id = request.args.get('drive_id', '')

    if current_user.has_role('admin'):
        query = Application.query
    elif current_user.has_role('company'):
        company = Company.query.filter_by(user_id=current_user.id).first()
        if not company:
            return jsonify({"message": "Company profile not found"}), 404
        drive_ids = [d.id for d in company.drives]
        query = Application.query.filter(Application.drive_id.in_(drive_ids or [-1]))
    elif current_user.has_role('student'):
        student = Student.query.filter_by(user_id=current_user.id).first()
        if not student:
            return jsonify({"message": "Student profile not found"}), 404
        query = Application.query.filter_by(student_id=student.id)
    else:
        return jsonify({"message": "Unauthorized"}), 403

    if status:
        query = query.filter_by(status=status)
    if drive_id:
        query = query.filter_by(drive_id=int(drive_id))

    apps = query.order_by(Application.applied_on.desc()).all()
    return jsonify([_serialize_application(a) for a in apps])


@api.route('/applications', methods=['POST'])
@auth_token_required
@roles_required('student')
def create_application():
    student = Student.query.filter_by(user_id=current_user.id).first()
    if not student:
        return jsonify({"message": "Student profile not found"}), 404
    if student.blacklisted:
        return jsonify({"message": "You are blacklisted and cannot apply"}), 403

    data = request.get_json() or {}
    drive_id = data.get('drive_id')
    if not drive_id:
        return jsonify({"message": "drive_id is required"}), 400

    drive = PlacementDrive.query.get(drive_id)
    if not drive or drive.status != 'Approved':
        return jsonify({"message": "Drive not found or not open for applications"}), 404

    if drive.application_deadline and drive.application_deadline < date.today():
        return jsonify({"message": "Application deadline has passed"}), 400

    if not _is_eligible(student, drive):
        return jsonify({
            "message": "You do not meet the eligibility criteria for this drive"
        }), 403

    existing = Application.query.filter_by(
        student_id=student.id, drive_id=drive.id
    ).first()
    if existing:
        return jsonify({"message": "Already applied to this drive"}), 409

    try:
        app_rec = Application(
            student_id=student.id,
            drive_id=drive.id,
            status='Applied',
            notes=data.get('notes', '')
        )
        db.session.add(app_rec)
        db.session.commit()
        _clear_stats_cache()
        return jsonify({"message": "Application submitted successfully", "id": app_rec.id}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"Error: {str(e)}"}), 500


@api.route('/applications/<int:app_id>', methods=['PUT'])
@auth_token_required
def update_application(app_id):
    apprec = Application.query.get_or_404(app_id)
    data = request.get_json() or {}

    if current_user.has_role('company'):
        company = Company.query.filter_by(user_id=current_user.id).first()
        if not company or apprec.drive.company_id != company.id:
            return jsonify({"message": "Unauthorized"}), 403
    elif not current_user.has_role('admin'):
        return jsonify({"message": "Unauthorized"}), 403

    try:
        if 'status' in data:
            if data['status'] in ('Applied', 'Shortlisted', 'Selected', 'Rejected'):
                apprec.status = data['status']
            else:
                return jsonify({"message": "Invalid status"}), 400
        if 'notes' in data:
            apprec.notes = data['notes']
        db.session.commit()
        return jsonify({"message": "Application updated successfully"})
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"Error: {str(e)}"}), 500


@api.route('/applications/<int:app_id>', methods=['DELETE'])
@auth_token_required
def delete_application(app_id):
    apprec = Application.query.get_or_404(app_id)

    if current_user.has_role('student'):
        student = Student.query.filter_by(user_id=current_user.id).first()
        if not student or apprec.student_id != student.id:
            return jsonify({"message": "Unauthorized"}), 403
        if apprec.status != 'Applied':
            return jsonify({"message": "Can only withdraw while status is Applied"}), 400
    elif not current_user.has_role('admin'):
        return jsonify({"message": "Unauthorized"}), 403

    try:
        db.session.delete(apprec)
        db.session.commit()
        _clear_stats_cache()
        return jsonify({"message": "Application withdrawn successfully"})
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"Error: {str(e)}"}), 500


# --- DASHBOARDS ---
@api.route('/company/dashboard', methods=['GET'])
@auth_token_required
@roles_required('company')
def company_dashboard():
    company = Company.query.filter_by(user_id=current_user.id).first()
    if not company:
        return jsonify({"message": "Company profile not found"}), 404

    drives = company.drives
    total_apps = sum(len(d.applications) for d in drives)
    return jsonify({
        "company_name": company.user.name,
        "industry": company.industry,
        "approved": company.approved,
        "hr_contact": company.hr_contact,
        "website": company.website,
        "total_drives": len(drives),
        "pending_drives": sum(1 for d in drives if d.status == 'Pending'),
        "approved_drives": sum(1 for d in drives if d.status == 'Approved'),
        "total_applicants": total_apps,
        "drives": [
            {
                "id": d.id,
                "job_title": d.job_title,
                "status": d.status,
                "deadline": d.application_deadline.isoformat() if d.application_deadline else None,
                "applicant_count": len(d.applications),
            }
            for d in drives
        ]
    })


@api.route('/student/dashboard', methods=['GET'])
@auth_token_required
@roles_required('student')
def student_dashboard():
    student = Student.query.filter_by(user_id=current_user.id).first()
    if not student:
        return jsonify({"message": "Student profile not found"}), 404

    apps = student.applications
    open_drives = PlacementDrive.query.filter_by(status='Approved').count()
    return jsonify({
        "student_name": student.user.name,
        "cgpa": student.cgpa,
        "branch": student.branch,
        "graduation_year": student.graduation_year,
        "active_applications": sum(1 for a in apps if a.status in ('Applied', 'Shortlisted')),
        "selected_offers": sum(1 for a in apps if a.status == 'Selected'),
        "total_applications": len(apps),
        "open_drives": open_drives,
    })


# --- SEARCH ---
@api.route('/search', methods=['GET'])
@auth_token_required
def search():
    query = request.args.get('q', '')
    search_type = request.args.get('type', 'all')
    if not query:
        return jsonify({"message": "Search query is required"}), 400

    results = {"companies": [], "students": [], "drives": []}

    if search_type in ('companies', 'all'):
        companies = Company.query.join(User).filter(
            or_(User.name.contains(query), Company.industry.contains(query))
        ).all()
        results["companies"] = [{
            "id": c.id, "name": c.user.name,
            "industry": c.industry, "approved": c.approved
        } for c in companies]

    if search_type in ('students', 'all') and current_user.has_role('admin'):
        students = Student.query.join(User).filter(
            or_(User.name.contains(query), User.email.contains(query))
        ).all()
        results["students"] = [{
            "id": s.id, "name": s.user.name, "email": s.user.email, "branch": s.branch
        } for s in students]

    if search_type in ('drives', 'all'):
        dquery = PlacementDrive.query.filter(
            or_(
                PlacementDrive.job_title.contains(query),
                PlacementDrive.job_description.contains(query)
            )
        )
        if current_user.has_role('student'):
            dquery = dquery.filter(PlacementDrive.status.in_(['Approved', 'Closed']))
        drives = dquery.all()
        results["drives"] = [{
            "id": d.id, "job_title": d.job_title,
            "company_name": d.company.user.name if d.company else "N/A",
            "status": d.status
        } for d in drives]

    return jsonify(results)


# --- CSV EXPORT (async via Celery when available) ---
@api.route('/student/export-csv', methods=['POST'])
@auth_token_required
@roles_required('student')
def trigger_csv_export():
    student = Student.query.filter_by(user_id=current_user.id).first()
    if not student:
        return jsonify({"message": "Student profile not found"}), 404

    try:
        from backend.tasks import export_applications_data
        task = export_applications_data.delay(student.id, student.user.email)
        return jsonify({
            "message": "Export job queued. You will be notified when ready.",
            "task_id": task.id
        }), 202
    except Exception:
        # Fallback: sync export if Celery/Redis unavailable
        applications = Application.query.filter_by(
            student_id=student.id
        ).order_by(Application.applied_on.desc()).all()
        rows = [['Student ID', 'Student Name', 'Company Name', 'Drive Title',
                 'Application Status', 'Application Date', 'Deadline']]
        for a in applications:
            rows.append([
                student.id,
                student.user.name,
                a.drive.company.user.name if a.drive and a.drive.company else 'N/A',
                a.drive.job_title if a.drive else 'N/A',
                a.status,
                a.applied_on.strftime('%Y-%m-%d %H:%M') if a.applied_on else '',
                a.drive.application_deadline.isoformat() if a.drive and a.drive.application_deadline else '',
            ])
        return jsonify({
            "message": f"Export completed (sync). {len(applications)} records.",
            "data": rows
        }), 200


# --- BACKGROUND TASKS ---
@api.route('/tasks/daily-reminders', methods=['POST'])
@auth_token_required
@roles_required('admin')
def trigger_daily_reminders():
    try:
        from backend.tasks import daily_deadline_reminders
        task = daily_deadline_reminders.delay()
        return jsonify({"message": "Daily reminders queued", "task_id": task.id}), 200
    except Exception as e:
        return jsonify({"message": f"Error: {str(e)}"}), 500


@api.route('/tasks/monthly-reports', methods=['POST'])
@auth_token_required
@roles_required('admin')
def trigger_monthly_reports():
    try:
        from backend.tasks import generate_monthly_admin_report
        task = generate_monthly_admin_report.delay()
        return jsonify({"message": "Monthly report queued", "task_id": task.id}), 200
    except Exception as e:
        return jsonify({"message": f"Error: {str(e)}"}), 500


@api.route('/tasks/status', methods=['GET'])
@auth_token_required
@roles_required('admin')
def check_task_status():
    try:
        import redis
        r = redis.Redis(host='127.0.0.1', port=6379)
        ok = r.ping()
        return jsonify({
            "redis_connected": bool(ok),
            "message": "Task queue is operational" if ok else "Redis connection failed"
        }), 200
    except Exception as e:
        return jsonify({
            "redis_connected": False,
            "message": f"Task queue error: {str(e)}"
        }), 500
