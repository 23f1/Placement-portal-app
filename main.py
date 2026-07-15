from flask import Flask, render_template
from backend.models import db, User, Role, Branch, Company, Student, PlacementDrive
from flask_security import Security, SQLAlchemyUserDatastore, hash_password
from flask_caching import Cache
from backend.api import api
from datetime import date, timedelta

app = Flask(__name__)
app.config['SECRET_KEY'] = 'super-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///ppa.sqlite3'
app.config['SECURITY_PASSWORD_SALT'] = 'salty-password'
app.config['SECURITY_TOKEN_AUTHENTICATION_HEADER'] = 'Authentication-Token'
app.config['SECURITY_PASSWORD_HASH'] = 'argon2'
app.config['SECURITY_REGISTERABLE'] = False
app.config['SECURITY_CHANGEABLE'] = True
app.config['SECURITY_RECOVERABLE'] = True
app.config['SECURITY_TRACKABLE'] = True

# Prefer Redis cache (Memurai); fall back to SimpleCache
try:
    import redis as redis_lib
    r = redis_lib.Redis(host='127.0.0.1', port=6379, socket_connect_timeout=1)
    r.ping()
    app.config['CACHE_TYPE'] = 'RedisCache'
    app.config['CACHE_REDIS_HOST'] = '127.0.0.1'
    app.config['CACHE_REDIS_PORT'] = 6379
    app.config['CACHE_DEFAULT_TIMEOUT'] = 300
    print("Cache: Redis")
except Exception:
    app.config['CACHE_TYPE'] = 'SimpleCache'
    app.config['CACHE_DEFAULT_TIMEOUT'] = 300
    print("Cache: SimpleCache (Redis unavailable)")

app.config['MAIL_SERVER'] = 'localhost'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = None
app.config['MAIL_PASSWORD'] = None

app.register_blueprint(api, url_prefix='/api')

db.init_app(app)
cache = Cache(app)

user_datastore = SQLAlchemyUserDatastore(db, User, Role)
security = Security(app, user_datastore)

with app.app_context():
    db.create_all()

    admin_role = user_datastore.find_or_create_role(name='admin', description='Administrator')
    company_role = user_datastore.find_or_create_role(name='company', description='Company')
    student_role = user_datastore.find_or_create_role(name='student', description='Student')

    if not user_datastore.find_user(email='admin@ppa.com'):
        user_datastore.create_user(
            email='admin@ppa.com',
            password=hash_password('admin123'),
            roles=[admin_role],
            name='Placement Administrator',
            fs_uniquifier='admin_unique_id',
            active=True
        )
        db.session.commit()

    branches_data = [
        ('Computer Science', 'CS branch for software, AI, systems'),
        ('Electronics', 'Electronics and communication engineering'),
        ('Mechanical', 'Mechanical engineering and design'),
        ('Civil', 'Civil engineering and infrastructure'),
        ('Information Technology', 'IT and networking'),
        ('Electrical', 'Power systems and electrical engineering'),
    ]
    for branch_name, branch_desc in branches_data:
        if not Branch.query.filter_by(name=branch_name).first():
            db.session.add(Branch(name=branch_name, description=branch_desc))
    db.session.commit()

    sample_students = [
        {
            'name': 'John Smith',
            'email': 'john.smith@student.com',
            'password': 'student123',
            'phone': '555-0101',
            'address': '123 Main St',
            'dob': date(2001, 6, 15),
            'cgpa': 8.2,
            'branch': 'Computer Science',
            'graduation_year': 2026,
        },
        {
            'name': 'Sarah Johnson',
            'email': 'sarah.johnson@student.com',
            'password': 'student123',
            'phone': '555-0102',
            'address': '456 Oak Ave',
            'dob': date(2002, 3, 22),
            'cgpa': 7.9,
            'branch': 'Information Technology',
            'graduation_year': 2026,
        },
    ]
    for s in sample_students:
        if not User.query.filter_by(email=s['email']).first():
            u = user_datastore.create_user(
                email=s['email'],
                password=hash_password(s['password']),
                name=s['name'],
                roles=[student_role],
                fs_uniquifier=s['email']
            )
            db.session.commit()
            db.session.add(Student(
                user_id=u.id,
                phone=s['phone'],
                address=s['address'],
                dob=s['dob'],
                cgpa=s['cgpa'],
                branch=s['branch'],
                graduation_year=s['graduation_year'],
            ))
            db.session.commit()

    sample_companies = [
        {
            'name': 'TechNova Solutions',
            'email': 'hr@technova.com',
            'password': 'company123',
            'industry': 'Software / IT',
            'years_active': 8,
            'hr_contact': 'Alice HR',
            'website': 'https://technova.example.com',
            'approved': True,
        },
        {
            'name': 'Global Systems Ltd',
            'email': 'careers@globalsys.com',
            'password': 'company123',
            'industry': 'Electronics',
            'years_active': 12,
            'hr_contact': 'Bob Recruiter',
            'website': 'https://globalsys.example.com',
            'approved': True,
        },
        {
            'name': 'InfraBuild Corp',
            'email': 'jobs@infrabuild.com',
            'password': 'company123',
            'industry': 'Civil / Construction',
            'years_active': 15,
            'hr_contact': 'Carol HR',
            'website': 'https://infrabuild.example.com',
            'approved': False,
        },
    ]
    for c in sample_companies:
        if not User.query.filter_by(email=c['email']).first():
            u = user_datastore.create_user(
                email=c['email'],
                password=hash_password(c['password']),
                name=c['name'],
                roles=[company_role],
                fs_uniquifier=c['email'],
                active=True
            )
            db.session.commit()
            db.session.add(Company(
                user_id=u.id,
                industry=c['industry'],
                years_active=c['years_active'],
                hr_contact=c['hr_contact'],
                website=c['website'],
                approved=c['approved'],
            ))
            db.session.commit()

    # Sample approved placement drives
    if PlacementDrive.query.count() == 0:
        technova = Company.query.join(User).filter(User.email == 'hr@technova.com').first()
        globalsys = Company.query.join(User).filter(User.email == 'careers@globalsys.com').first()
        deadline = date.today() + timedelta(days=14)
        soon = date.today() + timedelta(days=1)
        if technova:
            db.session.add(PlacementDrive(
                company_id=technova.id,
                job_title='Software Engineer Intern',
                job_description='Work on backend APIs and web apps. Strong Python/JS preferred.',
                eligibility_branch='Computer Science',
                eligibility_cgpa=7.0,
                eligibility_year=2026,
                application_deadline=deadline,
                status='Approved',
                location='Bangalore / Hybrid',
                package='Stipend 40k/month',
            ))
            db.session.add(PlacementDrive(
                company_id=technova.id,
                job_title='Full Stack Developer',
                job_description='Build full-stack features with Vue and Flask.',
                eligibility_branch='All',
                eligibility_cgpa=7.5,
                eligibility_year=2026,
                application_deadline=soon,
                status='Approved',
                location='Remote',
                package='8-12 LPA',
            ))
        if globalsys:
            db.session.add(PlacementDrive(
                company_id=globalsys.id,
                job_title='Embedded Systems Engineer',
                job_description='Firmware and hardware integration roles.',
                eligibility_branch='Electronics',
                eligibility_cgpa=7.0,
                eligibility_year=None,
                application_deadline=deadline,
                status='Approved',
                location='Hyderabad',
                package='10 LPA',
            ))
            db.session.add(PlacementDrive(
                company_id=globalsys.id,
                job_title='Graduate Trainee (Pending Approval)',
                job_description='Rotational trainee program.',
                eligibility_branch='All',
                eligibility_cgpa=6.5,
                application_deadline=deadline,
                status='Pending',
                location='Pune',
                package='6 LPA',
            ))
        db.session.commit()

    print("Database initialized successfully!")
    print("Admin: admin@ppa.com / admin123")
    print("Student: john.smith@student.com / student123")
    print("Company: hr@technova.com / company123")


@app.route('/')
def home():
    return render_template('index.html')


@app.route('/admin')
@app.route('/company')
@app.route('/student')
@app.route('/register')
@app.route('/register-company')
def spa_routes():
    return render_template('index.html')


@app.errorhandler(404)
def not_found(error):
    return render_template('index.html'), 404


@app.errorhandler(500)
def internal_error(error):
    return {"error": "Internal server error"}, 500


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
