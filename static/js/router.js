// Vue Router — Placement Portal

const Login = { template: '<login-component></login-component>' }
const Register = { template: '<register-component></register-component>' }
const RegisterCompany = { template: '<register-company-component></register-company-component>' }
const AdminDash = { template: '<admin-dash></admin-dash>' }
const CompanyDash = { template: '<company-dash></company-dash>' }
const StudentDash = { template: '<student-dash></student-dash>' }

const routes = [
  { path: '/', name: 'login', component: Login, meta: { requiresGuest: true } },
  { path: '/register', name: 'register', component: Register, meta: { requiresGuest: true } },
  { path: '/register-company', name: 'register-company', component: RegisterCompany, meta: { requiresGuest: true } },
  { path: '/admin', name: 'admin', component: AdminDash, meta: { requiresAuth: true, role: 'admin' } },
  { path: '/company', name: 'company', component: CompanyDash, meta: { requiresAuth: true, role: 'company' } },
  { path: '/student', name: 'student', component: StudentDash, meta: { requiresAuth: true, role: 'student' } },
]

const router = VueRouter.createRouter({
  history: VueRouter.createWebHashHistory(),
  routes,
})

router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('auth_token')
  const role = localStorage.getItem('user_role')
  const isAuthenticated = !!token

  if (to.meta.requiresAuth) {
    if (!isAuthenticated) {
      next({ name: 'login' })
      return
    }
    if (to.meta.role && to.meta.role !== role) {
      alert("Access denied!")
      if (role === 'admin') next({ name: 'admin' })
      else if (role === 'company') next({ name: 'company' })
      else if (role === 'student') next({ name: 'student' })
      else next({ name: 'login' })
      return
    }
  }

  if (to.meta.requiresGuest && isAuthenticated) {
    if (role === 'admin') next({ name: 'admin' })
    else if (role === 'company') next({ name: 'company' })
    else if (role === 'student') next({ name: 'student' })
    else next()
    return
  }

  next()
})

window.addEventListener('storage', (e) => {
  if (e.key === 'auth_token' && e.newValue === null) {
    router.push({ name: 'login' })
  }
})
