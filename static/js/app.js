// Placement Portal Application - Vue.js 3 SPA
const { createApp } = Vue;

const app = createApp({
    data() {
        return { isLoading: false };
    }
});

function authHeaders() {
    return {
        'Authentication-Token': localStorage.getItem('auth_token'),
        'Content-Type': 'application/json'
    };
}

function statusBadge(status) {
    const map = {
        Applied: 'badge bg-primary',
        Shortlisted: 'badge bg-info text-dark',
        Selected: 'badge bg-success',
        Rejected: 'badge bg-danger',
        Pending: 'badge bg-warning text-dark',
        Approved: 'badge bg-success',
        Closed: 'badge bg-secondary'
    };
    return map[status] || 'badge bg-secondary';
}

function fmtDate(s) {
    if (!s) return 'N/A';
    return new Date(s).toLocaleDateString();
}

function fmtDateTime(s) {
    if (!s) return 'N/A';
    return new Date(s).toLocaleString();
}

// --- LOGIN ---
app.component('login-component', {
    template: `
    <div class="container mt-5">
        <div class="row justify-content-center">
            <div class="col-md-5">
                <div class="card shadow">
                    <div class="card-header bg-primary text-white text-center py-3">
                        <h4 class="mb-0"><i class="fas fa-briefcase"></i> Placement Portal</h4>
                        <small>Campus Recruitment System</small>
                    </div>
                    <div class="card-body p-4">
                        <form @submit.prevent="login">
                            <div class="mb-3">
                                <label class="form-label">Email</label>
                                <input v-model="form.email" type="email" class="form-control" required>
                            </div>
                            <div class="mb-3">
                                <label class="form-label">Password</label>
                                <input v-model="form.password" type="password" class="form-control" required>
                            </div>
                            <div v-if="error" class="alert alert-danger py-2">{{ error }}</div>
                            <button type="submit" class="btn btn-primary w-100" :disabled="loading">
                                {{ loading ? 'Signing in...' : 'Login' }}
                            </button>
                        </form>
                        <div class="text-center mt-3">
                            <p class="mb-1">Student? <router-link to="/register">Register</router-link></p>
                            <p class="mb-0">Company? <router-link to="/register-company">Register company</router-link></p>
                        </div>
                        <div class="mt-3 p-3 bg-light rounded small text-muted">
                            <strong>Demo:</strong><br>
                            Admin: admin@ppa.com / admin123<br>
                            Student: john.smith@student.com / student123<br>
                            Company: hr@technova.com / company123
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>`,
    data() {
        return { form: { email: '', password: '' }, error: null, loading: false };
    },
    methods: {
        async login() {
            this.loading = true;
            this.error = null;
            try {
                const res = await fetch('/api/login', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(this.form)
                });
                const data = await res.json();
                if (res.ok) {
                    localStorage.setItem('auth_token', data.token);
                    localStorage.setItem('user_role', data.role);
                    localStorage.setItem('user_name', data.name);
                    localStorage.setItem('user_id', data.id);
                    localStorage.setItem('user_email', data.email);
                    if (data.role === 'admin') this.$router.push('/admin');
                    else if (data.role === 'company') this.$router.push('/company');
                    else this.$router.push('/student');
                } else {
                    this.error = data.message || 'Login failed';
                }
            } catch (e) {
                this.error = 'Cannot reach server';
            } finally {
                this.loading = false;
            }
        }
    }
});

// --- STUDENT REGISTER ---
app.component('register-component', {
    template: `
    <div class="container mt-4">
        <div class="row justify-content-center">
            <div class="col-md-6">
                <div class="card shadow">
                    <div class="card-header bg-success text-white">
                        <h4 class="mb-0"><i class="fas fa-user-graduate"></i> Student Registration</h4>
                    </div>
                    <div class="card-body">
                        <form @submit.prevent="register">
                            <div class="mb-2"><label class="form-label">Full Name *</label>
                                <input v-model="form.name" class="form-control" required></div>
                            <div class="mb-2"><label class="form-label">Email *</label>
                                <input v-model="form.email" type="email" class="form-control" required></div>
                            <div class="mb-2"><label class="form-label">Password *</label>
                                <input v-model="form.password" type="password" class="form-control" required minlength="6"></div>
                            <div class="row">
                                <div class="col-md-6 mb-2"><label class="form-label">Phone</label>
                                    <input v-model="form.phone" class="form-control"></div>
                                <div class="col-md-6 mb-2"><label class="form-label">CGPA</label>
                                    <input v-model.number="form.cgpa" type="number" step="0.01" min="0" max="10" class="form-control"></div>
                            </div>
                            <div class="row">
                                <div class="col-md-6 mb-2"><label class="form-label">Branch</label>
                                    <select v-model="form.branch" class="form-select">
                                        <option value="">Select</option>
                                        <option v-for="b in branches" :key="b.id" :value="b.name">{{ b.name }}</option>
                                    </select></div>
                                <div class="col-md-6 mb-2"><label class="form-label">Graduation Year</label>
                                    <input v-model.number="form.graduation_year" type="number" class="form-control" placeholder="2026"></div>
                            </div>
                            <div class="mb-3"><label class="form-label">Address</label>
                                <textarea v-model="form.address" class="form-control" rows="2"></textarea></div>
                            <div v-if="error" class="alert alert-danger py-2">{{ error }}</div>
                            <div v-if="success" class="alert alert-success py-2">{{ success }}</div>
                            <button class="btn btn-success w-100" :disabled="loading">Register</button>
                        </form>
                        <div class="text-center mt-3"><router-link to="/">Back to Login</router-link></div>
                    </div>
                </div>
            </div>
        </div>
    </div>`,
    data() {
        return {
            form: { name: '', email: '', password: '', phone: '', address: '', cgpa: '', branch: '', graduation_year: '' },
            branches: [], error: null, success: null, loading: false
        };
    },
    async mounted() {
        try {
            const res = await fetch('/api/branches');
            if (res.ok) this.branches = await res.json();
        } catch (e) {}
    },
    methods: {
        async register() {
            this.loading = true; this.error = null; this.success = null;
            try {
                const res = await fetch('/api/register', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(this.form)
                });
                const data = await res.json();
                if (res.ok) {
                    this.success = data.message;
                    setTimeout(() => this.$router.push('/'), 2000);
                } else this.error = data.message;
            } catch (e) {
                this.error = 'Registration failed';
            } finally { this.loading = false; }
        }
    }
});

// --- COMPANY REGISTER ---
app.component('register-company-component', {
    template: `
    <div class="container mt-4">
        <div class="row justify-content-center">
            <div class="col-md-6">
                <div class="card shadow">
                    <div class="card-header bg-success text-white">
                        <h4 class="mb-0"><i class="fas fa-building"></i> Company Registration</h4>
                    </div>
                    <div class="card-body">
                        <p class="text-muted small">After registration, wait for admin approval before creating placement drives.</p>
                        <form @submit.prevent="register">
                            <div class="mb-2"><label class="form-label">Company Name *</label>
                                <input v-model="form.name" class="form-control" required></div>
                            <div class="mb-2"><label class="form-label">HR Email *</label>
                                <input v-model="form.email" type="email" class="form-control" required></div>
                            <div class="mb-2"><label class="form-label">Password *</label>
                                <input v-model="form.password" type="password" class="form-control" required minlength="6"></div>
                            <div class="mb-2"><label class="form-label">Industry *</label>
                                <input v-model="form.industry" class="form-control" required></div>
                            <div class="row">
                                <div class="col-md-6 mb-2"><label class="form-label">HR Contact</label>
                                    <input v-model="form.hr_contact" class="form-control"></div>
                                <div class="col-md-6 mb-2"><label class="form-label">Years Active</label>
                                    <input v-model.number="form.years_active" type="number" min="0" class="form-control"></div>
                            </div>
                            <div class="mb-2"><label class="form-label">Website</label>
                                <input v-model="form.website" type="url" class="form-control" placeholder="https://"></div>
                            <div class="mb-3"><label class="form-label">Description</label>
                                <textarea v-model="form.description" class="form-control" rows="2"></textarea></div>
                            <div v-if="error" class="alert alert-danger py-2">{{ error }}</div>
                            <div v-if="success" class="alert alert-success py-2">{{ success }}</div>
                            <button class="btn btn-success w-100" :disabled="loading">Register Company</button>
                        </form>
                        <div class="text-center mt-3"><router-link to="/">Back to Login</router-link></div>
                    </div>
                </div>
            </div>
        </div>
    </div>`,
    data() {
        return {
            form: { name: '', email: '', password: '', industry: '', hr_contact: '', years_active: 0, website: '', description: '' },
            error: null, success: null, loading: false
        };
    },
    methods: {
        async register() {
            this.loading = true; this.error = null; this.success = null;
            try {
                const res = await fetch('/api/register/company', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(this.form)
                });
                const data = await res.json();
                if (res.ok) {
                    this.success = data.message;
                    setTimeout(() => this.$router.push('/'), 2500);
                } else this.error = data.message;
            } catch (e) {
                this.error = 'Registration failed';
            } finally { this.loading = false; }
        }
    }
});

// --- ADMIN DASHBOARD ---
app.component('admin-dash', {
    template: `
    <div>
        <nav class="navbar navbar-dark bg-dark p-3">
            <div class="container-fluid">
                <span class="navbar-brand mb-0 h1"><i class="fas fa-briefcase"></i> Placement Admin</span>
                <div>
                    <span class="text-light me-3">{{ userName }}</span>
                    <button @click="logout" class="btn btn-outline-light btn-sm">Logout</button>
                </div>
            </div>
        </nav>
        <div class="container-fluid mt-4">
            <div class="row mb-4">
                <div class="col-md-3" v-for="card in statCards" :key="card.label">
                    <div class="card text-white mb-2" :class="card.cls">
                        <div class="card-body py-3">
                            <h4 class="mb-0">{{ card.value }}</h4>
                            <small>{{ card.label }}</small>
                        </div>
                    </div>
                </div>
            </div>

            <ul class="nav nav-tabs">
                <li class="nav-item" v-for="t in tabs" :key="t.id">
                    <a href="#" class="nav-link" :class="{active: tab===t.id}" @click.prevent="tab=t.id">{{ t.label }}</a>
                </li>
            </ul>

            <div class="mt-3">
                <!-- Companies -->
                <div v-if="tab==='companies'">
                    <div class="card">
                        <div class="card-header d-flex justify-content-between">
                            <strong>Companies</strong>
                            <input v-model="searchCompanies" class="form-control form-control-sm w-auto" placeholder="Search...">
                        </div>
                        <div class="card-body table-responsive">
                            <table class="table table-hover table-sm">
                                <thead><tr>
                                    <th>Name</th><th>Industry</th><th>HR</th><th>Drives</th><th>Status</th><th>Actions</th>
                                </tr></thead>
                                <tbody>
                                    <tr v-for="c in filteredCompanies" :key="c.id">
                                        <td>{{ c.name }}<br><small class="text-muted">{{ c.email }}</small></td>
                                        <td>{{ c.industry }}</td>
                                        <td>{{ c.hr_contact || '—' }}</td>
                                        <td>{{ c.drive_count }}</td>
                                        <td>
                                            <span class="badge" :class="c.approved ? 'bg-success' : 'bg-warning text-dark'">
                                                {{ c.approved ? 'Approved' : 'Pending' }}
                                            </span>
                                            <span v-if="c.blacklisted" class="badge bg-danger">Blacklisted</span>
                                        </td>
                                        <td>
                                            <button v-if="!c.approved" class="btn btn-sm btn-success me-1" @click="setCompany(c,{approved:true})">Approve</button>
                                            <button v-if="c.approved" class="btn btn-sm btn-outline-warning me-1" @click="setCompany(c,{approved:false})">Unapprove</button>
                                            <button class="btn btn-sm btn-outline-danger" @click="setCompany(c,{blacklisted:true,active:false})">Blacklist</button>
                                        </td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>

                <!-- Drives -->
                <div v-if="tab==='drives'">
                    <div class="card">
                        <div class="card-header d-flex justify-content-between">
                            <strong>Placement Drives</strong>
                            <input v-model="searchDrives" class="form-control form-control-sm w-auto" placeholder="Search drives...">
                        </div>
                        <div class="card-body table-responsive">
                            <table class="table table-hover table-sm">
                                <thead><tr>
                                    <th>Title</th><th>Company</th><th>Eligibility</th><th>Deadline</th><th>Applicants</th><th>Status</th><th>Actions</th>
                                </tr></thead>
                                <tbody>
                                    <tr v-for="d in filteredDrives" :key="d.id">
                                        <td>{{ d.job_title }}</td>
                                        <td>{{ d.company_name }}</td>
                                        <td class="small">
                                            {{ d.eligibility_branch }} · CGPA ≥ {{ d.eligibility_cgpa }}
                                            <span v-if="d.eligibility_year"> · {{ d.eligibility_year }}</span>
                                        </td>
                                        <td>{{ fmtDate(d.application_deadline) }}</td>
                                        <td>{{ d.applicant_count }}</td>
                                        <td><span :class="statusBadge(d.status)">{{ d.status }}</span></td>
                                        <td>
                                            <button v-if="d.status==='Pending'" class="btn btn-sm btn-success me-1"
                                                @click="setDriveStatus(d,'Approved')">Approve</button>
                                            <button v-if="d.status==='Pending'" class="btn btn-sm btn-outline-danger me-1"
                                                @click="setDriveStatus(d,'Closed')">Reject</button>
                                            <button v-if="d.status==='Approved'" class="btn btn-sm btn-secondary"
                                                @click="setDriveStatus(d,'Closed')">Close</button>
                                        </td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>

                <!-- Students -->
                <div v-if="tab==='students'">
                    <div class="card">
                        <div class="card-header d-flex justify-content-between">
                            <strong>Students</strong>
                            <input v-model="searchStudents" class="form-control form-control-sm w-auto" placeholder="Search...">
                        </div>
                        <div class="card-body table-responsive">
                            <table class="table table-sm table-striped">
                                <thead><tr>
                                    <th>Name</th><th>Branch</th><th>CGPA</th><th>Year</th><th>Apps</th><th>Actions</th>
                                </tr></thead>
                                <tbody>
                                    <tr v-for="s in filteredStudents" :key="s.id">
                                        <td>{{ s.name }}<br><small>{{ s.email }}</small></td>
                                        <td>{{ s.branch || '—' }}</td>
                                        <td>{{ s.cgpa }}</td>
                                        <td>{{ s.graduation_year || '—' }}</td>
                                        <td>{{ s.total_applications }}</td>
                                        <td>
                                            <button class="btn btn-sm btn-outline-danger"
                                                @click="deactivateStudent(s)">Deactivate</button>
                                        </td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>

                <!-- Applications -->
                <div v-if="tab==='applications'">
                    <div class="card">
                        <div class="card-header"><strong>All Applications</strong></div>
                        <div class="card-body table-responsive">
                            <table class="table table-sm">
                                <thead><tr>
                                    <th>Student</th><th>Drive</th><th>Company</th><th>Date</th><th>Status</th>
                                </tr></thead>
                                <tbody>
                                    <tr v-for="a in applications" :key="a.id">
                                        <td>{{ a.student_name }}</td>
                                        <td>{{ a.drive_title }}</td>
                                        <td>{{ a.company_name }}</td>
                                        <td>{{ fmtDateTime(a.applied_on) }}</td>
                                        <td><span :class="statusBadge(a.status)">{{ a.status }}</span></td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>

                <!-- Branches -->
                <div v-if="tab==='branches'">
                    <div class="row">
                        <div class="col-md-4">
                            <div class="card">
                                <div class="card-header">Add Branch</div>
                                <div class="card-body">
                                    <form @submit.prevent="addBranch">
                                        <input v-model="branchForm.name" class="form-control mb-2" placeholder="Name" required>
                                        <textarea v-model="branchForm.description" class="form-control mb-2" rows="2" placeholder="Description"></textarea>
                                        <button class="btn btn-info w-100">Add</button>
                                    </form>
                                </div>
                            </div>
                        </div>
                        <div class="col-md-8">
                            <div class="row">
                                <div class="col-md-6 mb-2" v-for="b in branches" :key="b.id">
                                    <div class="border rounded p-3">
                                        <strong>{{ b.name }}</strong>
                                        <p class="small text-muted mb-0">{{ b.description }}</p>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- Tasks -->
                <div v-if="tab==='tasks'">
                    <div class="alert alert-info">Redis + Celery power these jobs. Core portal works without them; demos use the worker.</div>
                    <div class="row">
                        <div class="col-md-4 mb-3">
                            <div class="card"><div class="card-body">
                                <h6>Daily Deadline Reminders</h6>
                                <button class="btn btn-info btn-sm" @click="runTask('daily')" :disabled="busy">Trigger</button>
                                <div v-if="taskMsg.daily" class="small mt-2">{{ taskMsg.daily }}</div>
                            </div></div>
                        </div>
                        <div class="col-md-4 mb-3">
                            <div class="card"><div class="card-body">
                                <h6>Monthly Admin Report</h6>
                                <button class="btn btn-success btn-sm" @click="runTask('monthly')" :disabled="busy">Trigger</button>
                                <div v-if="taskMsg.monthly" class="small mt-2">{{ taskMsg.monthly }}</div>
                            </div></div>
                        </div>
                        <div class="col-md-4 mb-3">
                            <div class="card"><div class="card-body">
                                <h6>Queue Status</h6>
                                <button class="btn btn-secondary btn-sm" @click="runTask('status')" :disabled="busy">Check</button>
                                <div v-if="taskMsg.status" class="small mt-2">{{ taskMsg.status }}</div>
                            </div></div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>`,
    data() {
        return {
            userName: localStorage.getItem('user_name') || 'Admin',
            tab: 'companies',
            tabs: [
                { id: 'companies', label: 'Companies' },
                { id: 'drives', label: 'Drives' },
                { id: 'students', label: 'Students' },
                { id: 'applications', label: 'Applications' },
                { id: 'branches', label: 'Branches' },
                { id: 'tasks', label: 'Background Tasks' },
            ],
            stats: {},
            companies: [], drives: [], students: [], applications: [], branches: [],
            searchCompanies: '', searchStudents: '', searchDrives: '',
            branchForm: { name: '', description: '' },
            busy: false,
            taskMsg: { daily: '', monthly: '', status: '' },
            statusBadge, fmtDate, fmtDateTime
        };
    },
    computed: {
        statCards() {
            return [
                { label: 'Companies', value: this.stats.companies || 0, cls: 'bg-primary' },
                { label: 'Students', value: this.stats.students || 0, cls: 'bg-success' },
                { label: 'Drives', value: this.stats.drives || 0, cls: 'bg-warning text-dark' },
                { label: 'Pending Drives', value: this.stats.pending_drives || 0, cls: 'bg-info' },
            ];
        },
        filteredCompanies() {
            const q = this.searchCompanies.toLowerCase();
            if (!q) return this.companies;
            return this.companies.filter(c =>
                (c.name || '').toLowerCase().includes(q) ||
                (c.industry || '').toLowerCase().includes(q)
            );
        },
        filteredStudents() {
            const q = this.searchStudents.toLowerCase();
            if (!q) return this.students;
            return this.students.filter(s =>
                (s.name || '').toLowerCase().includes(q) ||
                (s.email || '').toLowerCase().includes(q)
            );
        },
        filteredDrives() {
            const q = this.searchDrives.toLowerCase();
            if (!q) return this.drives;
            return this.drives.filter(d =>
                (d.job_title || '').toLowerCase().includes(q) ||
                (d.company_name || '').toLowerCase().includes(q)
            );
        }
    },
    async mounted() {
        await this.reload();
    },
    methods: {
        async reload() {
            const h = authHeaders();
            const [stats, companies, drives, students, applications, branches] = await Promise.all([
                fetch('/api/dashboard-stats', { headers: h }).then(r => r.ok ? r.json() : {}),
                fetch('/api/companies', { headers: h }).then(r => r.ok ? r.json() : []),
                fetch('/api/drives', { headers: h }).then(r => r.ok ? r.json() : []),
                fetch('/api/students', { headers: h }).then(r => r.ok ? r.json() : []),
                fetch('/api/applications', { headers: h }).then(r => r.ok ? r.json() : []),
                fetch('/api/branches').then(r => r.ok ? r.json() : []),
            ]);
            this.stats = stats; this.companies = companies; this.drives = drives;
            this.students = students; this.applications = applications; this.branches = branches;
        },
        async setCompany(c, body) {
            const res = await fetch(`/api/companies/${c.id}`, {
                method: 'PUT', headers: authHeaders(), body: JSON.stringify(body)
            });
            const data = await res.json();
            if (!res.ok) alert(data.message);
            await this.reload();
        },
        async setDriveStatus(d, status) {
            const res = await fetch(`/api/drives/${d.id}`, {
                method: 'PUT', headers: authHeaders(), body: JSON.stringify({ status })
            });
            const data = await res.json();
            if (!res.ok) alert(data.message);
            await this.reload();
        },
        async deactivateStudent(s) {
            if (!confirm('Deactivate this student?')) return;
            await fetch(`/api/students/${s.id}`, {
                method: 'PUT', headers: authHeaders(),
                body: JSON.stringify({ blacklisted: true, active: false })
            });
            await this.reload();
        },
        async addBranch() {
            const res = await fetch('/api/branches', {
                method: 'POST', headers: authHeaders(), body: JSON.stringify(this.branchForm)
            });
            const data = await res.json();
            if (res.ok) {
                this.branchForm = { name: '', description: '' };
                await this.reload();
            } else alert(data.message);
        },
        async runTask(kind) {
            this.busy = true;
            try {
                if (kind === 'daily') {
                    const res = await fetch('/api/tasks/daily-reminders', { method: 'POST', headers: authHeaders() });
                    const data = await res.json();
                    this.taskMsg.daily = data.message + (data.task_id ? ` (${data.task_id})` : '');
                } else if (kind === 'monthly') {
                    const res = await fetch('/api/tasks/monthly-reports', { method: 'POST', headers: authHeaders() });
                    const data = await res.json();
                    this.taskMsg.monthly = data.message + (data.task_id ? ` (${data.task_id})` : '');
                } else {
                    const res = await fetch('/api/tasks/status', { headers: authHeaders() });
                    const data = await res.json();
                    this.taskMsg.status = data.message;
                }
            } catch (e) {
                this.taskMsg[kind] = 'Failed — is Celery/Redis running?';
            } finally { this.busy = false; }
        },
        logout() {
            localStorage.clear();
            this.$router.push('/');
        }
    }
});

// --- COMPANY DASHBOARD ---
app.component('company-dash', {
    template: `
    <div>
        <nav class="navbar navbar-dark bg-success p-3">
            <div class="container-fluid">
                <span class="navbar-brand mb-0 h1"><i class="fas fa-building"></i> Company Portal</span>
                <div>
                    <span class="text-light me-3">{{ userName }}</span>
                    <button @click="logout" class="btn btn-outline-light btn-sm">Logout</button>
                </div>
            </div>
        </nav>
        <div class="container-fluid mt-4">
            <div v-if="dash && !dash.approved" class="alert alert-warning">
                Your company is <strong>pending admin approval</strong>. You can log in, but cannot create drives until approved.
            </div>
            <div class="row mb-3">
                <div class="col-md-3"><div class="card bg-primary text-white"><div class="card-body">
                    <h4>{{ dash.total_drives || 0 }}</h4><small>Total Drives</small>
                </div></div></div>
                <div class="col-md-3"><div class="card bg-success text-white"><div class="card-body">
                    <h4>{{ dash.approved_drives || 0 }}</h4><small>Approved Drives</small>
                </div></div></div>
                <div class="col-md-3"><div class="card bg-warning text-dark"><div class="card-body">
                    <h4>{{ dash.pending_drives || 0 }}</h4><small>Pending Approval</small>
                </div></div></div>
                <div class="col-md-3"><div class="card bg-info text-white"><div class="card-body">
                    <h4>{{ dash.total_applicants || 0 }}</h4><small>Total Applicants</small>
                </div></div></div>
            </div>

            <ul class="nav nav-tabs mb-3">
                <li class="nav-item"><a href="#" class="nav-link" :class="{active:tab==='drives'}" @click.prevent="tab='drives'">My Drives</a></li>
                <li class="nav-item"><a href="#" class="nav-link" :class="{active:tab==='create'}" @click.prevent="tab='create'">Create Drive</a></li>
                <li class="nav-item"><a href="#" class="nav-link" :class="{active:tab==='apps'}" @click.prevent="tab='apps'">Applications</a></li>
            </ul>

            <div v-if="tab==='drives'" class="card">
                <div class="card-header"><strong>Placement Drives</strong></div>
                <div class="card-body table-responsive">
                    <table class="table table-sm table-hover">
                        <thead><tr>
                            <th>Title</th><th>Deadline</th><th>Applicants</th><th>Status</th><th>Actions</th>
                        </tr></thead>
                        <tbody>
                            <tr v-for="d in drives" :key="d.id">
                                <td>{{ d.job_title }}</td>
                                <td>{{ fmtDate(d.application_deadline) }}</td>
                                <td>{{ d.applicant_count }}</td>
                                <td><span :class="statusBadge(d.status)">{{ d.status }}</span></td>
                                <td>
                                    <button v-if="d.status==='Approved'" class="btn btn-sm btn-outline-secondary"
                                        @click="closeDrive(d)">Close</button>
                                </td>
                            </tr>
                            <tr v-if="!drives.length"><td colspan="5" class="text-muted text-center">No drives yet</td></tr>
                        </tbody>
                    </table>
                </div>
            </div>

            <div v-if="tab==='create'" class="card">
                <div class="card-header"><strong>Create Placement Drive</strong></div>
                <div class="card-body">
                    <form class="row g-3" @submit.prevent="createDrive">
                        <div class="col-md-6">
                            <label class="form-label">Job Title *</label>
                            <input v-model="driveForm.job_title" class="form-control" required>
                        </div>
                        <div class="col-md-3">
                            <label class="form-label">Deadline *</label>
                            <input v-model="driveForm.application_deadline" type="date" class="form-control" required>
                        </div>
                        <div class="col-md-3">
                            <label class="form-label">Min CGPA</label>
                            <input v-model.number="driveForm.eligibility_cgpa" type="number" step="0.1" min="0" max="10" class="form-control">
                        </div>
                        <div class="col-md-4">
                            <label class="form-label">Eligible Branch</label>
                            <select v-model="driveForm.eligibility_branch" class="form-select">
                                <option value="All">All</option>
                                <option v-for="b in branches" :key="b.id" :value="b.name">{{ b.name }}</option>
                            </select>
                        </div>
                        <div class="col-md-4">
                            <label class="form-label">Graduation Year (optional)</label>
                            <input v-model.number="driveForm.eligibility_year" type="number" class="form-control" placeholder="2026">
                        </div>
                        <div class="col-md-4">
                            <label class="form-label">Package / Stipend</label>
                            <input v-model="driveForm.package" class="form-control">
                        </div>
                        <div class="col-md-6">
                            <label class="form-label">Location</label>
                            <input v-model="driveForm.location" class="form-control">
                        </div>
                        <div class="col-12">
                            <label class="form-label">Job Description</label>
                            <textarea v-model="driveForm.job_description" class="form-control" rows="3"></textarea>
                        </div>
                        <div class="col-12">
                            <button class="btn btn-success" :disabled="!dash.approved || creating">
                                {{ creating ? 'Creating...' : 'Submit for Admin Approval' }}
                            </button>
                        </div>
                    </form>
                </div>
            </div>

            <div v-if="tab==='apps'" class="card">
                <div class="card-header d-flex justify-content-between">
                    <strong>Student Applications</strong>
                    <select v-model="appFilter" class="form-select form-select-sm w-auto" @change="loadApps">
                        <option value="">All</option>
                        <option>Applied</option>
                        <option>Shortlisted</option>
                        <option>Selected</option>
                        <option>Rejected</option>
                    </select>
                </div>
                <div class="card-body table-responsive">
                    <table class="table table-sm">
                        <thead><tr>
                            <th>Student</th><th>Branch/CGPA</th><th>Drive</th><th>Date</th><th>Status</th><th>Actions</th>
                        </tr></thead>
                        <tbody>
                            <tr v-for="a in applications" :key="a.id">
                                <td>{{ a.student_name }}<br><small>{{ a.student_email }}</small></td>
                                <td>{{ a.student_branch }} / {{ a.student_cgpa }}</td>
                                <td>{{ a.drive_title }}</td>
                                <td>{{ fmtDateTime(a.applied_on) }}</td>
                                <td><span :class="statusBadge(a.status)">{{ a.status }}</span></td>
                                <td>
                                    <button v-if="a.status==='Applied'" class="btn btn-sm btn-primary me-1"
                                        @click="setApp(a,'Shortlisted')">Shortlist</button>
                                    <button v-if="a.status!=='Selected'" class="btn btn-sm btn-success me-1"
                                        @click="setApp(a,'Selected')">Select</button>
                                    <button v-if="a.status!=='Rejected'" class="btn btn-sm btn-danger"
                                        @click="setApp(a,'Rejected')">Reject</button>
                                </td>
                            </tr>
                            <tr v-if="!applications.length"><td colspan="6" class="text-center text-muted">No applications</td></tr>
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>`,
    data() {
        return {
            userName: localStorage.getItem('user_name') || 'Company',
            tab: 'drives',
            dash: {},
            drives: [],
            applications: [],
            branches: [],
            appFilter: '',
            creating: false,
            driveForm: {
                job_title: '', job_description: '', application_deadline: '',
                eligibility_branch: 'All', eligibility_cgpa: 0, eligibility_year: '',
                location: '', package: ''
            },
            statusBadge, fmtDate, fmtDateTime
        };
    },
    async mounted() {
        await this.reload();
    },
    methods: {
        async reload() {
            const h = authHeaders();
            const [dash, drives, branches] = await Promise.all([
                fetch('/api/company/dashboard', { headers: h }).then(r => r.ok ? r.json() : {}),
                fetch('/api/drives', { headers: h }).then(r => r.ok ? r.json() : []),
                fetch('/api/branches').then(r => r.ok ? r.json() : []),
            ]);
            this.dash = dash; this.drives = drives; this.branches = branches;
            await this.loadApps();
        },
        async loadApps() {
            let url = '/api/applications';
            if (this.appFilter) url += `?status=${encodeURIComponent(this.appFilter)}`;
            const res = await fetch(url, { headers: authHeaders() });
            if (res.ok) this.applications = await res.json();
        },
        async createDrive() {
            this.creating = true;
            try {
                const body = { ...this.driveForm };
                if (!body.eligibility_year) body.eligibility_year = null;
                const res = await fetch('/api/drives', {
                    method: 'POST', headers: authHeaders(), body: JSON.stringify(body)
                });
                const data = await res.json();
                if (res.ok) {
                    alert(data.message);
                    this.driveForm = {
                        job_title: '', job_description: '', application_deadline: '',
                        eligibility_branch: 'All', eligibility_cgpa: 0, eligibility_year: '',
                        location: '', package: ''
                    };
                    this.tab = 'drives';
                    await this.reload();
                } else alert(data.message);
            } finally { this.creating = false; }
        },
        async closeDrive(d) {
            if (!confirm('Close this drive?')) return;
            await fetch(`/api/drives/${d.id}`, {
                method: 'PUT', headers: authHeaders(), body: JSON.stringify({ status: 'Closed' })
            });
            await this.reload();
        },
        async setApp(a, status) {
            const res = await fetch(`/api/applications/${a.id}`, {
                method: 'PUT', headers: authHeaders(), body: JSON.stringify({ status })
            });
            if (!res.ok) {
                const data = await res.json();
                alert(data.message);
            }
            await this.loadApps();
            await this.reload();
        },
        logout() {
            localStorage.clear();
            this.$router.push('/');
        }
    }
});

// --- STUDENT DASHBOARD ---
app.component('student-dash', {
    template: `
    <div>
        <nav class="navbar navbar-dark bg-info p-3">
            <div class="container-fluid">
                <span class="navbar-brand mb-0 h1"><i class="fas fa-user-graduate"></i> Student Portal</span>
                <div>
                    <span class="text-light me-3">{{ userName }}</span>
                    <button @click="logout" class="btn btn-outline-light btn-sm">Logout</button>
                </div>
            </div>
        </nav>
        <div class="container-fluid mt-4">
            <div class="row mb-3">
                <div class="col-md-3"><div class="card bg-success text-white"><div class="card-body">
                    <h4>{{ dash.open_drives || 0 }}</h4><small>Open Drives</small>
                </div></div></div>
                <div class="col-md-3"><div class="card bg-primary text-white"><div class="card-body">
                    <h4>{{ dash.active_applications || 0 }}</h4><small>Active Applications</small>
                </div></div></div>
                <div class="col-md-3"><div class="card bg-warning text-dark"><div class="card-body">
                    <h4>{{ dash.selected_offers || 0 }}</h4><small>Selected</small>
                </div></div></div>
                <div class="col-md-3"><div class="card bg-secondary text-white"><div class="card-body">
                    <h4>{{ profile.cgpa ?? '—' }}</h4><small>{{ profile.branch || 'Profile' }}</small>
                </div></div></div>
            </div>

            <ul class="nav nav-tabs mb-3">
                <li class="nav-item"><a href="#" class="nav-link" :class="{active:tab==='drives'}" @click.prevent="tab='drives'">Placement Drives</a></li>
                <li class="nav-item"><a href="#" class="nav-link" :class="{active:tab==='apps'}" @click.prevent="tab='apps'">My Applications</a></li>
                <li class="nav-item"><a href="#" class="nav-link" :class="{active:tab==='profile'}" @click.prevent="tab='profile'">My Profile</a></li>
            </ul>

            <div v-if="tab==='drives'" class="card">
                <div class="card-header d-flex flex-wrap gap-2 justify-content-between align-items-center">
                    <strong>Approved Placement Drives</strong>
                    <div class="d-flex gap-2">
                        <input v-model="search" class="form-control form-control-sm" placeholder="Search drives..." @input="loadDrives">
                        <select v-model="branchFilter" class="form-select form-select-sm" @change="loadDrives">
                            <option value="">All branches</option>
                            <option v-for="b in branches" :key="b.id" :value="b.name">{{ b.name }}</option>
                        </select>
                        <div class="form-check form-switch mt-1">
                            <input class="form-check-input" type="checkbox" v-model="eligibleOnly" id="elig">
                            <label class="form-check-label small" for="elig">Eligible only</label>
                        </div>
                    </div>
                </div>
                <div class="card-body">
                    <div class="row">
                        <div class="col-md-6 mb-3" v-for="d in visibleDrives" :key="d.id">
                            <div class="card h-100 border">
                                <div class="card-body">
                                    <div class="d-flex justify-content-between">
                                        <h5 class="card-title mb-1">{{ d.job_title }}</h5>
                                        <span :class="statusBadge(d.status)">{{ d.status }}</span>
                                    </div>
                                    <p class="text-muted small mb-1">{{ d.company_name }} · {{ d.location || 'Location TBA' }}</p>
                                    <p class="small">{{ d.job_description }}</p>
                                    <ul class="small mb-2">
                                        <li>Branch: {{ d.eligibility_branch }}</li>
                                        <li>Min CGPA: {{ d.eligibility_cgpa }}</li>
                                        <li v-if="d.eligibility_year">Year: {{ d.eligibility_year }}</li>
                                        <li>Deadline: {{ fmtDate(d.application_deadline) }}</li>
                                        <li v-if="d.package">Package: {{ d.package }}</li>
                                    </ul>
                                    <div v-if="d.already_applied">
                                        <span class="badge bg-secondary">Already applied — {{ d.my_status }}</span>
                                    </div>
                                    <div v-else-if="d.status==='Approved'">
                                        <span v-if="!d.eligible" class="text-danger small d-block mb-1">Not eligible</span>
                                        <button class="btn btn-primary btn-sm"
                                            :disabled="!d.eligible || applying===d.id"
                                            @click="apply(d)">
                                            {{ applying===d.id ? 'Applying...' : 'Apply Now' }}
                                        </button>
                                    </div>
                                    <div v-else class="text-muted small">Drive closed</div>
                                </div>
                            </div>
                        </div>
                        <div v-if="!visibleDrives.length" class="col-12 text-muted text-center">
                            No placement drives match your filters.
                        </div>
                    </div>
                </div>
            </div>

            <div v-if="tab==='apps'" class="card">
                <div class="card-header d-flex justify-content-between">
                    <strong>Application History</strong>
                    <button class="btn btn-success btn-sm" @click="exportCSV" :disabled="exporting">
                        {{ exporting ? 'Exporting...' : 'Export CSV' }}
                    </button>
                </div>
                <div class="card-body table-responsive">
                    <div v-if="exportMsg" class="alert alert-info py-2">{{ exportMsg }}</div>
                    <table class="table table-sm table-striped">
                        <thead><tr>
                            <th>Drive</th><th>Company</th><th>Applied</th><th>Status</th><th></th>
                        </tr></thead>
                        <tbody>
                            <tr v-for="a in applications" :key="a.id">
                                <td>{{ a.drive_title }}</td>
                                <td>{{ a.company_name }}</td>
                                <td>{{ fmtDateTime(a.applied_on) }}</td>
                                <td><span :class="statusBadge(a.status)">{{ a.status }}</span></td>
                                <td>
                                    <button v-if="a.status==='Applied'" class="btn btn-sm btn-outline-danger"
                                        @click="withdraw(a)">Withdraw</button>
                                </td>
                            </tr>
                            <tr v-if="!applications.length"><td colspan="5" class="text-center text-muted">No applications yet</td></tr>
                        </tbody>
                    </table>
                </div>
            </div>

            <div v-if="tab==='profile'" class="card">
                <div class="card-header"><strong>Edit Profile</strong></div>
                <div class="card-body">
                    <form class="row g-3" @submit.prevent="saveProfile">
                        <div class="col-md-6">
                            <label class="form-label">Name</label>
                            <input v-model="profile.name" class="form-control" required>
                        </div>
                        <div class="col-md-6">
                            <label class="form-label">Phone</label>
                            <input v-model="profile.phone" class="form-control">
                        </div>
                        <div class="col-md-4">
                            <label class="form-label">CGPA</label>
                            <input v-model.number="profile.cgpa" type="number" step="0.01" class="form-control">
                        </div>
                        <div class="col-md-4">
                            <label class="form-label">Branch</label>
                            <select v-model="profile.branch" class="form-select">
                                <option value="">Select</option>
                                <option v-for="b in branches" :key="b.id" :value="b.name">{{ b.name }}</option>
                            </select>
                        </div>
                        <div class="col-md-4">
                            <label class="form-label">Graduation Year</label>
                            <input v-model.number="profile.graduation_year" type="number" class="form-control">
                        </div>
                        <div class="col-12">
                            <label class="form-label">Address</label>
                            <textarea v-model="profile.address" class="form-control" rows="2"></textarea>
                        </div>
                        <div class="col-12">
                            <button class="btn btn-info text-white">Save Profile</button>
                            <span v-if="profileMsg" class="ms-2 text-success">{{ profileMsg }}</span>
                        </div>
                    </form>
                </div>
            </div>
        </div>
    </div>`,
    data() {
        return {
            userName: localStorage.getItem('user_name') || 'Student',
            tab: 'drives',
            dash: {},
            profile: {},
            drives: [],
            applications: [],
            branches: [],
            search: '',
            branchFilter: '',
            eligibleOnly: false,
            applying: null,
            exporting: false,
            exportMsg: '',
            profileMsg: '',
            statusBadge, fmtDate, fmtDateTime
        };
    },
    computed: {
        visibleDrives() {
            let list = this.drives || [];
            if (this.eligibleOnly) list = list.filter(d => d.eligible);
            return list;
        }
    },
    async mounted() {
        await this.reload();
    },
    methods: {
        async reload() {
            const h = authHeaders();
            const [dash, profile, applications, branches] = await Promise.all([
                fetch('/api/student/dashboard', { headers: h }).then(r => r.ok ? r.json() : {}),
                fetch('/api/student/me', { headers: h }).then(r => r.ok ? r.json() : {}),
                fetch('/api/applications', { headers: h }).then(r => r.ok ? r.json() : []),
                fetch('/api/branches').then(r => r.ok ? r.json() : []),
            ]);
            this.dash = dash; this.profile = profile;
            this.applications = applications; this.branches = branches;
            await this.loadDrives();
        },
        async loadDrives() {
            const params = new URLSearchParams();
            if (this.search) params.set('search', this.search);
            if (this.branchFilter) params.set('branch', this.branchFilter);
            const q = params.toString() ? `?${params}` : '';
            const res = await fetch(`/api/drives${q}`, { headers: authHeaders() });
            if (res.ok) this.drives = await res.json();
        },
        async apply(d) {
            this.applying = d.id;
            try {
                const res = await fetch('/api/applications', {
                    method: 'POST', headers: authHeaders(),
                    body: JSON.stringify({ drive_id: d.id })
                });
                const data = await res.json();
                if (res.ok) {
                    alert(data.message);
                    await this.reload();
                } else alert(data.message);
            } finally { this.applying = null; }
        },
        async withdraw(a) {
            if (!confirm('Withdraw this application?')) return;
            const res = await fetch(`/api/applications/${a.id}`, {
                method: 'DELETE', headers: authHeaders()
            });
            const data = await res.json();
            if (!res.ok) alert(data.message);
            await this.reload();
        },
        async exportCSV() {
            this.exporting = true; this.exportMsg = '';
            try {
                const res = await fetch('/api/student/export-csv', {
                    method: 'POST', headers: authHeaders()
                });
                const data = await res.json();
                this.exportMsg = data.message || 'Done';
                if (data.data && data.data.length) {
                    const csv = data.data.map(row =>
                        row.map(cell => `"${String(cell).replace(/"/g, '""')}"`).join(',')
                    ).join('\n');
                    const blob = new Blob([csv], { type: 'text/csv' });
                    const url = URL.createObjectURL(blob);
                    const a = document.createElement('a');
                    a.href = url; a.download = 'my_applications.csv'; a.click();
                    URL.revokeObjectURL(url);
                }
            } catch (e) {
                this.exportMsg = 'Export failed';
            } finally { this.exporting = false; }
        },
        async saveProfile() {
            this.profileMsg = '';
            const res = await fetch(`/api/students/${this.profile.id}`, {
                method: 'PUT', headers: authHeaders(),
                body: JSON.stringify({
                    name: this.profile.name,
                    phone: this.profile.phone,
                    address: this.profile.address,
                    cgpa: this.profile.cgpa,
                    branch: this.profile.branch,
                    graduation_year: this.profile.graduation_year
                })
            });
            const data = await res.json();
            if (res.ok) {
                this.profileMsg = 'Saved!';
                localStorage.setItem('user_name', this.profile.name);
                this.userName = this.profile.name;
                await this.loadDrives();
            } else alert(data.message);
        },
        logout() {
            localStorage.clear();
            this.$router.push('/');
        }
    }
});

app.use(router);
app.mount('#app');
