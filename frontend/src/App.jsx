import { useEffect, useState, createContext, useContext } from 'react'
import {
  Routes, Route, Navigate, NavLink, useNavigate, useLocation
} from 'react-router-dom'

import {
  LayoutDashboard, ShoppingCart, ArrowLeftRight, ClipboardList,
  PackageMinus, Boxes, ShieldCheck, Users, LogOut, Menu, X,
  Search, Plus, RefreshCw, Download, Eye, EyeOff, Activity,
  Package, CheckCircle2, AlertCircle
} from 'lucide-react'

import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip,
  CartesianGrid, PieChart, Pie, Cell
} from 'recharts'

import api from './services/api'

const AuthContext = createContext(null)
const useAuth = () => useContext(AuthContext)

const navItems = [
  ['Dashboard', '/', 'LayoutDashboard'],
  ['Purchases', '/purchases', 'ShoppingCart'],
  ['Transfers', '/transfers', 'ArrowLeftRight'],
  ['Assignments', '/assignments', 'ClipboardList'],
  ['Expenditures', '/expenditures', 'PackageMinus'],
  ['Inventory', '/inventory', 'Boxes'],
  ['Audit Logs', '/audit-logs', 'ShieldCheck'],
  ['User Management', '/users', 'Users']
]

const IconMap = {
  LayoutDashboard,
  ShoppingCart,
  ArrowLeftRight,
  ClipboardList,
  PackageMinus,
  Boxes,
  ShieldCheck,
  Users
}

/* ================= APPLICATION ================= */

function App() {
  const [user, setUser] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem('miltrack_user') || 'null')
    } catch {
      return null
    }
  })

  const [token, setToken] = useState(
    localStorage.getItem('miltrack_token')
  )

  const auth = {
    user,
    token,

    setSession: (u, t) => {
      setUser(u)
      setToken(t)
      localStorage.setItem('miltrack_user', JSON.stringify(u))
      localStorage.setItem('miltrack_token', t)
    },

    logout: () => {
      setUser(null)
      setToken(null)
      localStorage.removeItem('miltrack_user')
      localStorage.removeItem('miltrack_token')
    }
  }

  return (
    <AuthContext.Provider value={auth}>
      <Routes>
        <Route
          path="/login"
          element={token ? <Navigate to="/" replace /> : <Login />}
        />

        <Route
          path="/register"
          element={token ? <Navigate to="/" replace /> : <Login />}
        />

        <Route
          path="/verify-email"
          element={<VerifyEmail />}
        />

        <Route
          path="/*"
          element={token ? <Shell /> : <Navigate to="/login" replace />}
        />
      </Routes>
    </AuthContext.Provider>
  )
}

/* ================= LOGIN / REGISTRATION ================= */

function Login() {
  const { setSession } = useAuth()
  const nav = useNavigate()
  const location = useLocation()

  const params = new URLSearchParams(location.search)
  const invitationToken = params.get('token')

  const [mode, setMode] = useState(
    location.pathname === '/register' ? 'signup' : 'login'
  )

  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [invitation, setInvitation] = useState(null)

  const [showPassword, setShowPassword] = useState(false)
  const [showConfirm, setShowConfirm] = useState(false)

  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)
  const [validating, setValidating] = useState(false)

  useEffect(() => {
    setMode(location.pathname === '/register' ? 'signup' : 'login')
    setError('')
    setNotice('')
    setPassword('')
    setConfirmPassword('')
  }, [location.pathname])

  useEffect(() => {
    if (location.pathname !== '/register' || !invitationToken) {
      setInvitation(null)
      setValidating(false)
      setError('')
      return
    }

    let cancelled = false

    async function validateInvitation() {
      setValidating(true)
      setError('')
      setInvitation(null)

      try {
        const r = await api.get('/invitations/validate', {
          params: { token: invitationToken }
        })

        if (cancelled) return

        const data = r.data.invitation || r.data

        setInvitation(data)
        setEmail(data.email || '')
        setName(data.name || '')
      } catch (err) {
        if (!cancelled) {
          setError(
            err.response?.data?.error ||
            'This invitation is invalid, expired or already used.'
          )
        }
      } finally {
        if (!cancelled) setValidating(false)
      }
    }

    validateInvitation()

    return () => {
      cancelled = true
    }
  }, [location.pathname, invitationToken])

  async function submit(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    setNotice('')

    try {
      if (mode === 'login') {
        const r = await api.post('/auth/login', {
          email: email.trim(),
          password
        })

        setSession(r.data.user, r.data.access_token)
        nav('/')
        return
      }

      if (password.length < 10) {
        setError('Password must contain at least 10 characters.')
        return
      }

      if (password !== confirmPassword) {
        setError('Passwords do not match.')
        return
      }

      if (invitationToken) {
        if (!invitation) {
          setError('A valid administrator invitation is required.')
          return
        }

        await api.post('/invitations/accept', {
          token: invitationToken,
          password
        })

        setNotice('Account created successfully. You can now sign in.')
        setPassword('')
        setConfirmPassword('')

        setTimeout(() => nav('/login'), 1800)
        return
      }

      if (!name.trim()) {
        setError('Please enter your full name.')
        return
      }

      const response = await api.post('/auth/signup', {
        name: name.trim(),
        email: email.trim(),
        password
      })

      setNotice(
        response.data?.message ||
        'Registration submitted. Check your email to verify your account. An administrator must approve it before you can sign in.'
      )

      setPassword('')
      setConfirmPassword('')
    } catch (err) {
      const code = err.response?.data?.code
      const message = err.response?.data?.error

      if (code === 'EMAIL_NOT_VERIFIED') {
        setError('Please verify your email address before signing in.')
      } else if (code === 'PENDING_APPROVAL') {
        setError('Your email is verified. Your account is waiting for administrator approval.')
      } else if (code === 'REGISTRATION_REJECTED') {
        setError('Your registration was rejected. Please contact the administrator.')
      } else {
        setError(
          message ||
          'Unable to complete the request. Please check the API connection.'
        )
      }
    } finally {
      setBusy(false)
    }
  }

  function requestPasswordHelp() {
    setError('')
    setNotice(
      'For password assistance, please contact your MILTRACK system administrator.'
    )
  }

  return (
    <div className="mil-login-page">
      <style>{`
        .mil-login-page {
          min-height:100svh;height:100svh;overflow:hidden;position:relative;
          display:flex;flex-direction:column;color:#f4f6f8;
          background:linear-gradient(110deg,rgba(5,12,17,.88),rgba(5,12,17,.62)),
          url('/miltrack-bg.webp') center/cover no-repeat,#101a20;
        }
        .mil-login-overlay {position:absolute;inset:0;pointer-events:none;
          background:radial-gradient(circle at 18% 48%,rgba(174,139,69,.14),transparent 38%);}
        .mil-login-header,.mil-login-footer {position:relative;z-index:1;flex-shrink:0;
          display:flex;align-items:center;justify-content:space-between;padding:16px 5vw;}
        .mil-brand {display:flex;align-items:center;gap:12px;}
        .mil-brand strong {display:block;letter-spacing:3px;font-size:20px;}
        .mil-brand span {display:block;font-size:9px;letter-spacing:2px;opacity:.72;margin-top:3px;}
        .mil-brand-emblem,.mil-auth-icon {display:grid;place-items:center;color:#d8b66b;
          border:1px solid rgba(216,182,107,.55);background:rgba(216,182,107,.09);}
        .mil-brand-emblem {width:46px;height:46px;border-radius:10px;}
        .mil-header-status {font-size:10px;letter-spacing:1.5px;color:#d8dfe2;}
        .mil-status-dot,.mil-base-indicator {display:inline-block;width:7px;height:7px;
          border-radius:50%;background:#8bbf86;margin-right:8px;box-shadow:0 0 10px #8bbf86;}
        .mil-login-content {position:relative;z-index:1;flex:1;min-height:0;
          width:min(1120px,90vw);margin:0 auto;display:grid;
          grid-template-columns:minmax(0,1fr) minmax(340px,430px);
          align-items:center;gap:clamp(28px,6vw,90px);padding:12px 0;}
        .mil-intro {max-width:600px;}
        .mil-kicker,.mil-auth-label {color:#d8b66b;font-size:10px;letter-spacing:2px;font-weight:700;}
        .mil-intro h1 {font-size:clamp(36px,5vw,66px);line-height:1.02;letter-spacing:2px;margin:14px 0;}
        .mil-intro h1 span {color:#d8b66b;}
        .mil-description {max-width:510px;color:#c1c9cc;line-height:1.65;font-size:14px;}
        .mil-feature-list {display:grid;gap:13px;margin:24px 0;color:#dce2e3;font-size:13px;}
        .mil-feature-list div {display:flex;align-items:center;gap:11px;}
        .mil-feature-list svg {color:#d8b66b;}
        .mil-base-strip {display:flex;flex-wrap:wrap;gap:18px;font-size:9px;letter-spacing:1px;}
        .mil-base-strip div {display:flex;align-items:center;gap:4px;}
        .mil-base-strip small {opacity:.6;margin-left:3px;}
        .mil-base-indicator {width:5px;height:5px;margin:0 3px 0 0;}
        .mil-auth-panel {width:100%;box-sizing:border-box;padding:clamp(22px,3vw,34px);
          border:1px solid rgba(216,182,107,.3);border-radius:14px;
          background:rgba(12,20,25,.91);box-shadow:0 22px 70px rgba(0,0,0,.42);
          backdrop-filter:blur(12px);max-height:100%;overflow:auto;}
        .mil-auth-top {display:flex;align-items:center;gap:14px;}
        .mil-auth-icon {width:48px;height:48px;border-radius:10px;flex-shrink:0;}
        .mil-auth-top h2 {font-size:24px;margin:5px 0 0;}
        .mil-auth-description {color:#aeb9bd;font-size:12px;line-height:1.55;margin:16px 0 20px;}
        .mil-login-form {display:grid;gap:14px;}
        .mil-login-form label {display:grid;gap:7px;min-width:0;}
        .mil-login-form label>span {color:#d2d8d9;font-size:9px;letter-spacing:1.3px;font-weight:700;}
        .mil-login-form input {box-sizing:border-box;width:100%;height:43px;padding:0 12px;
          border:1px solid #39474c;border-radius:6px;outline:none;background:#101a20;
          color:#f5f6f6;font-size:13px;}
        .mil-login-form input:focus {border-color:#d8b66b;box-shadow:0 0 0 2px rgba(216,182,107,.12);}
        .mil-login-form input::placeholder {color:#78868b;}
        .mil-password-field {position:relative;}
        .mil-password-field input {padding-right:44px;}
        .mil-password-toggle {position:absolute;right:5px;top:4px;width:35px;height:35px;
          display:grid;place-items:center;border:0;background:transparent;color:#aeb9bd;cursor:pointer;}
        .mil-submit-button {width:100%;min-height:45px;display:flex;align-items:center;
          justify-content:space-between;padding:0 15px;border:0;border-radius:6px;
          background:#b89450;color:#11191d;font-size:10px;font-weight:800;
          letter-spacing:1px;cursor:pointer;margin-top:3px;}
        .mil-submit-button:disabled {opacity:.55;cursor:not-allowed;}
        .mil-login-help {display:flex;flex-direction:column;gap:10px;margin-top:15px;
          color:#aeb9bd;font-size:11px;line-height:1.5;}
        .mil-login-help button {align-self:flex-start;padding:0;border:0;background:none;
          color:#e0c27e;font:inherit;cursor:pointer;text-decoration:underline;}
        .mil-auth-footer {display:flex;justify-content:center;align-items:center;gap:7px;
          border-top:1px solid #344147;margin-top:19px;padding-top:14px;
          color:#849196;font-size:8px;letter-spacing:1px;}
        .mil-message {display:flex;align-items:center;gap:8px;padding:9px 10px;
          border-radius:5px;font-size:11px;margin:9px 0;}
        .mil-message.error {color:#ffb3aa;background:rgba(160,45,35,.16);}
        .mil-message.success {color:#b9dfb5;background:rgba(60,130,70,.14);}
        .mil-invitation-details {display:grid;gap:7px;padding:10px;margin:10px 0;
          background:rgba(255,255,255,.04);border-radius:6px;}
        .mil-invitation-details div {display:flex;justify-content:space-between;gap:12px;font-size:10px;}
        .mil-invitation-details span {color:#9ba8ad;letter-spacing:.8px;}
        .mil-login-footer {color:#849196;font-size:8px;letter-spacing:1px;}
        @media(max-width:760px) {
          .mil-login-page {height:100svh;min-height:100svh;}
          .mil-login-header {padding:12px 5vw;}
          .mil-brand strong {font-size:17px;}
          .mil-brand-emblem {width:39px;height:39px;}
          .mil-header-status {font-size:8px;}
          .mil-login-content {width:min(460px,90vw);display:flex;justify-content:center;padding:8px 0;}
          .mil-intro {display:none;}
          .mil-auth-panel {padding:20px;max-height:100%;overflow-y:auto;}
          .mil-auth-top h2 {font-size:22px;}
          .mil-auth-description {margin:12px 0 16px;}
          .mil-login-form {gap:11px;}
          .mil-login-form input {height:41px;}
          .mil-login-footer {padding:8px 5vw;justify-content:center;text-align:center;}
          .mil-login-footer span:last-child {display:none;}
        }
        @media(max-height:650px) and (min-width:761px) {
          .mil-login-header {padding-top:8px;padding-bottom:8px;}
          .mil-login-footer {padding-top:6px;padding-bottom:6px;}
          .mil-auth-panel {padding:17px 22px;}
          .mil-auth-description {margin:9px 0 12px;}
          .mil-login-form {gap:9px;}
          .mil-login-form input {height:38px;}
          .mil-feature-list {gap:8px;margin:14px 0;}
        }
      `}</style>

      <div className="mil-login-overlay" />

      <header className="mil-login-header">
        <div className="mil-brand">
          <div className="mil-brand-emblem">
            <ShieldCheck size={27} />
          </div>
          <div>
            <strong>MILTRACK</strong>
            <span>LOGISTICS COMMAND SYSTEM</span>
          </div>
        </div>

        <div className="mil-header-status">
          <span className="mil-status-dot" />
          SECURE SYSTEM
        </div>
      </header>

      <main className="mil-login-content">
        <section className="mil-intro">
          <p className="mil-kicker">MILITARY ASSET MANAGEMENT SYSTEM</p>

          <h1>
            CONTROL.
            <br />
            ACCOUNTABILITY.
            <br />
            <span>READINESS.</span>
          </h1>

          <p className="mil-description">
            A centralized platform for managing equipment, inventory,
            logistics operations and asset accountability across bases.
          </p>

          <div className="mil-feature-list">
            <div><ShieldCheck size={19} /><span>Role-based access control</span></div>
            <div><Boxes size={19} /><span>Centralized inventory tracking</span></div>
            <div><Activity size={19} /><span>Operational activity monitoring</span></div>
          </div>

          <div className="mil-base-strip">
            <div><span className="mil-base-indicator" /><strong>NORTH BASE</strong><small>NB-01</small></div>
            <div><span className="mil-base-indicator" /><strong>CENTRAL BASE</strong><small>CB-02</small></div>
            <div><span className="mil-base-indicator" /><strong>SOUTH BASE</strong><small>SB-03</small></div>
          </div>
        </section>

        <section className="mil-auth-panel">
          <div className="mil-auth-top">
            <div className="mil-auth-icon"><ShieldCheck size={27} /></div>
            <div>
              <span className="mil-auth-label">
                {mode === 'signup'
                  ? invitationToken ? 'INVITED PERSONNEL' : 'NEW PERSONNEL REGISTRATION'
                  : 'AUTHORIZED PERSONNEL'}
              </span>
              <h2>{mode === 'signup' ? 'Create Account' : 'Secure Sign In'}</h2>
            </div>
          </div>

          <p className="mil-auth-description">
            {mode === 'signup'
              ? invitationToken
                ? 'Complete your account registration using your administrator invitation.'
                : 'Create your MILTRACK account. Verify your email address and wait for administrator approval.'
              : 'Sign in with your registered MILTRACK credentials to access the operations workspace.'}
          </p>

          {mode === 'signup' && validating && (
            <div className="mil-message success">
              <span className="spinner" />
              Validating administrator invitation...
            </div>
          )}

          {mode === 'signup' && invitationToken && invitation && (
            <div className="mil-message success">
              <CheckCircle2 size={17} />
              Valid invitation verified.
            </div>
          )}

          {mode === 'signup' && invitationToken && invitation && (
            <div className="mil-invitation-details">
              <div><span>PERSONNEL NAME</span><strong>{invitation.name || '—'}</strong></div>
              <div><span>ASSIGNED ROLE</span><strong>{invitation.role || '—'}</strong></div>
              <div><span>ASSIGNED BASE</span><strong>{invitation.base || 'Not applicable'}</strong></div>
            </div>
          )}

          <form className="mil-login-form" onSubmit={submit}>
            {mode === 'signup' && !invitationToken && (
              <label>
                <span>FULL NAME</span>
                <input
                  type="text"
                  value={name}
                  onChange={e => setName(e.target.value)}
                  placeholder="Enter your full name"
                  required
                />
              </label>
            )}

            <label>
              <span>EMAIL ADDRESS</span>
              <input
                type="email"
                value={email}
                onChange={e => setEmail(e.target.value)}
                placeholder="Enter your registered email"
                readOnly={mode === 'signup' && !!invitation}
                required
              />
            </label>

            <label>
              <span>{mode === 'signup' ? 'CREATE PASSWORD' : 'PASSWORD'}</span>
              <div className="mil-password-field">
                <input
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={e => setPassword(e.target.value)}
                  placeholder={mode === 'signup' ? 'Minimum 10 characters' : 'Enter your password'}
                  minLength={mode === 'signup' ? 10 : undefined}
                  required
                />
                <button
                  type="button"
                  className="mil-password-toggle"
                  onClick={() => setShowPassword(v => !v)}
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                >
                  {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
            </label>

            {mode === 'signup' && (
              <label>
                <span>CONFIRM PASSWORD</span>
                <div className="mil-password-field">
                  <input
                    type={showConfirm ? 'text' : 'password'}
                    value={confirmPassword}
                    onChange={e => setConfirmPassword(e.target.value)}
                    placeholder="Re-enter your password"
                    minLength={10}
                    required
                  />
                  <button
                    type="button"
                    className="mil-password-toggle"
                    onClick={() => setShowConfirm(v => !v)}
                    aria-label={showConfirm ? 'Hide password' : 'Show password'}
                  >
                    {showConfirm ? <EyeOff size={18} /> : <Eye size={18} />}
                  </button>
                </div>
              </label>
            )}

            {error && (
              <div className="mil-message error">
                <AlertCircle size={17} />
                <span>{error}</span>
              </div>
            )}

            {notice && (
              <div className="mil-message success">
                <CheckCircle2 size={17} />
                <span>{notice}</span>
              </div>
            )}

            <button
              className="mil-submit-button"
              type="submit"
              disabled={
                busy ||
                validating ||
                (mode === 'signup' && invitationToken && !invitation)
              }
            >
              {busy
                ? 'PLEASE WAIT...'
                : mode === 'signup'
                  ? invitationToken ? 'CREATE AUTHORIZED ACCOUNT' : 'REGISTER ACCOUNT'
                  : 'ACCESS OPERATIONS SYSTEM'}
              <span>→</span>
            </button>
          </form>

          {mode === 'login' && (
            <div className="mil-login-help">
              <button type="button" onClick={requestPasswordHelp}>Forgot password?</button>
              <button type="button" onClick={() => nav('/register')}>Create a new account</button>
              <span>New registrations require email verification and administrator approval.</span>
            </div>
          )}

          {mode === 'signup' && (
            <div className="mil-login-help">
              <button type="button" onClick={() => nav('/login')}>Return to sign in</button>
            </div>
          )}

          <div className="mil-auth-footer">
            <ShieldCheck size={15} />
            <span>RESTRICTED ACCESS · AUTHORIZED USERS ONLY</span>
          </div>
        </section>
      </main>

      <footer className="mil-login-footer">
        <span>MILTRACK · ASSET & LOGISTICS MANAGEMENT</span>
        <span>DEMO / DEVELOPMENT ENVIRONMENT</span>
      </footer>
    </div>
  )
}

/* ================= EMAIL VERIFICATION ================= */

function VerifyEmail() {
  const location = useLocation()
  const nav = useNavigate()

  const [status, setStatus] = useState('verifying')
  const [message, setMessage] = useState('Verifying your email address...')

  useEffect(() => {
    const params = new URLSearchParams(location.search)
    const verificationToken = params.get('token')

    if (!verificationToken) {
      setStatus('error')
      setMessage('Verification link is missing its token.')
      return
    }

    let cancelled = false

    async function verify() {
      try {
        const response = await api.get('/auth/verify-email', {
          params: { token: verificationToken }
        })

        if (cancelled) return

        setStatus('success')
        setMessage(
          response.data?.message ||
          'Your email has been verified. Your account is now waiting for administrator approval.'
        )
      } catch (error) {
        if (cancelled) return

        setStatus('error')
        setMessage(
          error.response?.data?.error ||
          'This verification link is invalid or expired.'
        )
      }
    }

    verify()

    return () => {
      cancelled = true
    }
  }, [location.search])

  return (
    <div className="mil-login-page">
      <div className="mil-login-overlay" />

      <header className="mil-login-header">
        <div className="mil-brand">
          <div className="mil-brand-emblem"><ShieldCheck size={27} /></div>
          <div>
            <strong>MILTRACK</strong>
            <span>LOGISTICS COMMAND SYSTEM</span>
          </div>
        </div>
      </header>

      <main
        className="mil-login-content"
        style={{ display: 'flex', justifyContent: 'center' }}
      >
        <section className="mil-auth-panel" style={{ maxWidth: 470 }}>
          <div className="mil-auth-top">
            <div className="mil-auth-icon"><ShieldCheck size={27} /></div>
            <div>
              <span className="mil-auth-label">EMAIL VERIFICATION</span>
              <h2>
                {status === 'verifying'
                  ? 'Please wait'
                  : status === 'success'
                    ? 'Email verified'
                    : 'Verification failed'}
              </h2>
            </div>
          </div>

          <p className="mil-auth-description">{message}</p>

          {status === 'verifying' && (
            <div className="mil-message success">
              <span className="spinner" />
              Checking your verification link...
            </div>
          )}

          {status === 'success' && (
            <div className="mil-message success">
              <CheckCircle2 size={17} />
              Email verification completed.
            </div>
          )}

          {status === 'error' && (
            <div className="mil-message error">
              <AlertCircle size={17} />
              {message}
            </div>
          )}

          <button
            className="mil-submit-button"
            type="button"
            disabled={status === 'verifying'}
            onClick={() => nav('/login')}
          >
            RETURN TO SIGN IN <span>→</span>
          </button>
        </section>
      </main>

      <footer className="mil-login-footer">
        <span>MILTRACK · ASSET & LOGISTICS MANAGEMENT</span>
      </footer>
    </div>
  )
}

/* ================= MAIN APPLICATION SHELL ================= */

function Shell() {
  const { user, logout } = useAuth()
  const [mobile, setMobile] = useState(false)
  const loc = useLocation()
  const nav = useNavigate()

  useEffect(() => setMobile(false), [loc.pathname])

  const visible = navItems
    .filter(([label]) => label !== 'User Management' || user?.role === 'ADMIN')
    .filter(([label]) =>
      label !== 'Audit Logs' ||
      ['ADMIN', 'BASE_COMMANDER'].includes(user?.role)
    )
    .filter(([label]) =>
      !['Assignments', 'Expenditures', 'Inventory', 'Dashboard'].includes(label) ||
      user?.role !== 'LOGISTICS_OFFICER'
    )

  function signout() {
    logout()
    nav('/login')
  }

  return (
    <div className="app-shell">
      <aside className={`sidebar ${mobile ? 'open' : ''}`}>
        <div className="sidebar-brand">
          <div className="brand-small">M</div>
          <div>
            <strong>MILTRACK</strong>
            <small>LOGISTICS COMMAND</small>
          </div>
          <button className="mobile-close" onClick={() => setMobile(false)}>
            <X />
          </button>
        </div>

        <div className="side-caption">WORKSPACE</div>

        <nav>
          {visible.map(([label, path, icon]) => {
            const I = IconMap[icon]

            return (
              <NavLink
                key={path}
                to={path}
                end={path === '/'}
                className={({ isActive }) =>
                  `nav-link ${isActive ? 'active' : ''}`
                }
              >
                <I size={18} />
                <span>{label}</span>
              </NavLink>
            )
          })}
        </nav>

        <div className="sidebar-bottom">
          <div className="online-dot" />
          Secure workspace <span>•</span> Local demo
        </div>
      </aside>

      {mobile && <div className="scrim" onClick={() => setMobile(false)} />}

      <main className="main-area">
        <header className="topbar">
          <button className="mobile-menu" onClick={() => setMobile(true)}>
            <Menu />
          </button>

          <div className="crumb">
            Operations <span>/</span>
            <strong>
              {navItems.find(x => x[1] === loc.pathname)?.[0] || 'Workspace'}
            </strong>
          </div>

          <div className="top-user">
            <div className="avatar">{user?.name?.[0] || 'U'}</div>
            <div className="user-meta">
              <strong>{user?.name}</strong>
              <small>{user?.role?.replaceAll('_', ' ')}</small>
            </div>
            <button className="logout-btn" title="Sign out" onClick={signout}>
              <LogOut size={17} />
            </button>
          </div>
        </header>

        <div className="page-container">
          <Routes>
            <Route
              path="/"
              element={
                user?.role === 'LOGISTICS_OFFICER'
                  ? <Navigate to="/purchases" replace />
                  : <Dashboard />
              }
            />

            <Route path="/purchases" element={<RecordsPage type="purchases" />} />
            <Route path="/transfers" element={<RecordsPage type="transfers" />} />
            <Route path="/assignments" element={<RecordsPage type="assignments" />} />
            <Route path="/expenditures" element={<RecordsPage type="expenditures" />} />
            <Route path="/inventory" element={<Inventory />} />
            <Route path="/audit-logs" element={<AuditLogs />} />
            <Route path="/users" element={<UsersPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </div>
      </main>
    </div>
  )
}
/* ================= PAGE HEADING ================= */

function PageHeading({ title, subtitle, action }) {
  return (
    <div className="page-heading">
      <div>
        <p className="eyebrow">MILTRACK / OPERATIONS</p>
        <h1>{title}</h1>
        <p className="muted">{subtitle}</p>
      </div>
      {action}
    </div>
  )
}

/* ================= DASHBOARD ================= */

function Dashboard() {
  const { user } = useAuth()

  const [data, setData] = useState(null)
  const [meta, setMeta] = useState({ bases: [], equipment: [] })

  const [filters, setFilters] = useState({
    start_date: `${new Date().getFullYear()}-01-01`,
    end_date: new Date().toISOString().slice(0, 10),
    base_id: '',
    equipment_id: ''
  })

  const [detail, setDetail] = useState(false)
  const [busy, setBusy] = useState(true)
  const [error, setError] = useState('')

  async function load() {
    setBusy(true)

    try {
      const [d, m] = await Promise.all([
        api.get('/dashboard', { params: filters }),
        api.get('/meta')
      ])

      setData(d.data)
      setMeta(m.data)
      setError('')
    } catch (e) {
      setError(e.response?.data?.error || 'Unable to load dashboard')
    } finally {
      setBusy(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  function change(k, v) {
    setFilters(p => ({ ...p, [k]: v }))
  }

  const metrics = data?.metrics || {}

  const cards = [
    ['Opening Balance', metrics.opening_balance, 'Starting stock'],
    ['Closing Balance', metrics.closing_balance, 'Current physical stock'],
    ['Net Movement', metrics.net_movement, 'Purchases + inbound − outbound'],
    ['Assigned', metrics.assigned, 'Currently assigned'],
    ['Expended', metrics.expended, 'Recorded expenditure']
  ]

  return (
    <>
      <PageHeading
        title="Dashboard"
        subtitle="A consolidated view of inventory movement and accountability."
        action={
          <button className="secondary-btn" onClick={load}>
            <RefreshCw size={16} /> Refresh
          </button>
        }
      />

      <div className="filter-bar">
        <label>
          From
          <input
            type="date"
            value={filters.start_date}
            onChange={e => change('start_date', e.target.value)}
          />
        </label>

        <label>
          To
          <input
            type="date"
            value={filters.end_date}
            onChange={e => change('end_date', e.target.value)}
          />
        </label>

        {user?.role === 'ADMIN' && (
          <label>
            Base
            <select
              value={filters.base_id}
              onChange={e => change('base_id', e.target.value)}
            >
              <option value="">All accessible bases</option>
              {meta.bases.map(b => (
                <option key={b.id} value={b.id}>{b.name}</option>
              ))}
            </select>
          </label>
        )}

        <label>
          Equipment
          <select
            value={filters.equipment_id}
            onChange={e => change('equipment_id', e.target.value)}
          >
            <option value="">All equipment</option>
            {meta.equipment.map(e => (
              <option key={e.id} value={e.id}>{e.name}</option>
            ))}
          </select>
        </label>

        <button className="primary-btn filter-apply" onClick={load}>
          Apply filters
        </button>
      </div>

      {error && <div className="alert error">{error}</div>}

      {busy ? <Loading /> : (
        <>
          <div className="metric-grid">
            {cards.map(([name, value, sub], i) => (
              <button
                key={name}
                className={`metric-card ${name === 'Net Movement' ? 'clickable' : ''}`}
                onClick={() => name === 'Net Movement' && setDetail(true)}
              >
                <div className="metric-top">
                  <span>{name}</span>
                  <span className={`metric-icon tone-${i}`}>
                    <Activity size={18} />
                  </span>
                </div>
                <strong>{Number(value || 0).toLocaleString()}</strong>
                <small>{sub}</small>
                {name === 'Net Movement' && <em>View movement details →</em>}
              </button>
            ))}
          </div>

          <div className="chart-grid">
            <section className="panel">
              <div className="panel-head">
                <div>
                  <h3>Monthly activity</h3>
                  <p>Inventory movements during selected period</p>
                </div>
              </div>
              <div className="chart-area">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data?.monthly_activity || []}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} />
                    <XAxis dataKey="month" />
                    <YAxis />
                    <Tooltip />
                    <Bar dataKey="purchases" fill="#2563eb" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="expenditures" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </section>

            <section className="panel">
              <div className="panel-head">
                <div>
                  <h3>Equipment movement</h3>
                  <p>Quantity by equipment</p>
                </div>
              </div>
              <div className="chart-area">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={data?.equipment_distribution || []}
                      dataKey="quantity"
                      nameKey="name"
                      outerRadius={88}
                      label
                    >
                      {(data?.equipment_distribution || []).map((x, i) => (
                        <Cell
                          key={x.name}
                          fill={['#2563eb', '#0f766e', '#f59e0b', '#64748b', '#8b5cf6'][i % 5]}
                        />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </section>
          </div>

          <section className="panel table-panel">
            <div className="panel-head">
              <div>
                <h3>Base inventory snapshot</h3>
                <p>Physical balance, assigned stock and availability</p>
              </div>
              <NavLink to="/inventory" className="text-link">
                View inventory →
              </NavLink>
            </div>
            <InventoryTable rows={data?.base_inventory || []} />
          </section>
        </>
      )}

      {detail && (
        <Modal
          title="Net movement breakdown"
          onClose={() => setDetail(false)}
        >
          <div className="movement-summary">
            <div><span>Purchases</span><strong>{metrics.purchases || 0}</strong></div>
            <div><span>Transfer in</span><strong>{metrics.transfer_in || 0}</strong></div>
            <div><span>Transfer out</span><strong>−{metrics.transfer_out || 0}</strong></div>
          </div>

          <div className="detail-columns">
            {[
              ['Purchases', data?.net_movement_details?.purchases],
              ['Transfer in', data?.net_movement_details?.transfer_in],
              ['Transfer out', data?.net_movement_details?.transfer_out]
            ].map(([title, items]) => (
              <div key={title}>
                <h4>{title}</h4>
                {(items || []).length
                  ? items.map((x, i) => (
                    <p className="detail-line" key={i}>
                      <span>{x.date} · {x.base} · {x.equipment}</span>
                      <b>{x.quantity}</b>
                    </p>
                  ))
                  : <p className="muted">No records in this period.</p>}
              </div>
            ))}
          </div>
        </Modal>
      )}
    </>
  )
}

/* ================= COMMON COMPONENTS ================= */

function Loading() {
  return (
    <div className="loading">
      <span className="spinner" />
      Loading records…
    </div>
  )
}

function Modal({ title, onClose, children }) {
  return (
    <div
      className="modal-backdrop"
      onMouseDown={e => e.target === e.currentTarget && onClose()}
    >
      <div className="modal">
        <div className="modal-head">
          <h2>{title}</h2>
          <button className="icon-button" onClick={onClose}>
            <X />
          </button>
        </div>
        {children}
      </div>
    </div>
  )
}

/* ================= RECORD CONFIGURATION ================= */

const configs = {
  purchases: {
    title: 'Purchases',
    subtitle: 'Register acquisitions and review purchase history.',
    endpoint: '/purchases',
    fields: [
      ['base_id', 'Base', 'base'],
      ['equipment_id', 'Equipment', 'equipment'],
      ['quantity', 'Quantity', 'number'],
      ['date', 'Purchase date', 'date'],
      ['reference', 'Supplier / reference', 'text'],
      ['remarks', 'Remarks', 'textarea']
    ]
  },

  transfers: {
    title: 'Transfers',
    subtitle: 'Move stock between bases with a complete movement trail.',
    endpoint: '/transfers',
    fields: [
      ['source_base_id', 'Source base', 'base_source'],
      ['destination_base_id', 'Destination base', 'base_destination'],
      ['equipment_id', 'Equipment', 'equipment'],
      ['quantity', 'Quantity', 'number'],
      ['date', 'Transfer date', 'date'],
      ['reference', 'Transfer reference', 'text'],
      ['remarks', 'Remarks', 'textarea']
    ]
  },

  assignments: {
    title: 'Assignments',
    subtitle: 'Track equipment issued to personnel and returns.',
    endpoint: '/assignments',
    fields: [
      ['base_id', 'Base', 'base'],
      ['equipment_id', 'Equipment', 'equipment'],
      ['personnel_id', 'Personnel ID', 'text'],
      ['personnel_name', 'Personnel name', 'text'],
      ['quantity', 'Quantity', 'number'],
      ['date', 'Assignment date', 'date'],
      ['remarks', 'Remarks', 'textarea']
    ]
  },

  expenditures: {
    title: 'Expenditures',
    subtitle: 'Record authorized consumption and stock write-offs.',
    endpoint: '/expenditures',
    fields: [
      ['base_id', 'Base', 'base'],
      ['equipment_id', 'Equipment', 'equipment'],
      ['quantity', 'Quantity', 'number'],
      ['date', 'Expenditure date', 'date'],
      ['reason', 'Reason', 'text'],
      ['reference', 'Reference', 'text'],
      ['remarks', 'Remarks', 'textarea']
    ]
  }
}

/* ================= RECORDS PAGE ================= */

function RecordsPage({ type }) {
  const cfg = configs[type]
  const { user } = useAuth()

  const [rows, setRows] = useState([])
  const [meta, setMeta] = useState({ bases: [], equipment: [] })
  const [open, setOpen] = useState(false)
  const [busy, setBusy] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [search, setSearch] = useState('')

  const [historyFilters, setHistoryFilters] = useState({
    start_date: '',
    end_date: '',
    equipment_id: ''
  })

  const [form, setForm] = useState({
    date: new Date().toISOString().slice(0, 10)
  })

  async function load() {
    setBusy(true)

    try {
      const [r, m] = await Promise.all([
        api.get(cfg.endpoint, {
          params: type === 'purchases' ? historyFilters : {}
        }),
        api.get('/meta')
      ])

      setRows(r.data.items || [])
      setMeta(m.data)
      setError('')
    } catch (e) {
      setError(e.response?.data?.error || 'Could not load records')
    } finally {
      setBusy(false)
    }
  }

  useEffect(() => {
    load()
  }, [type])

  function set(k, v) {
    setForm(p => ({ ...p, [k]: v }))
  }

  async function submit(e) {
    e.preventDefault()
    setSaving(true)
    setError('')

    try {
      const body = { ...form }

      ;[
        'base_id',
        'source_base_id',
        'destination_base_id',
        'equipment_id',
        'quantity'
      ].forEach(k => {
        if (body[k]) body[k] = Number(body[k])
      })

      await api.post(cfg.endpoint, body)

      setOpen(false)
      setForm({ date: new Date().toISOString().slice(0, 10) })
      setNotice('Record saved successfully.')
      await load()
    } catch (err) {
      setError(err.response?.data?.error || 'Unable to save record')
    } finally {
      setSaving(false)
    }
  }

  const filtered = rows.filter(r =>
    JSON.stringify(r).toLowerCase().includes(search.toLowerCase())
  )

  const canCreate = type !== 'assignments' && type !== 'expenditures'
    ? true
    : ['ADMIN', 'BASE_COMMANDER'].includes(user?.role)

  return (
    <>
      <PageHeading
        title={cfg.title}
        subtitle={cfg.subtitle}
        action={canCreate && (
          <button
            className="primary-btn"
            onClick={() => {
              setError('')
              setOpen(true)
            }}
          >
            <Plus size={17} /> New record
          </button>
        )}
      />

      {notice && (
        <div className="alert success">
          <CheckCircle2 size={16} />
          {notice}
          <button onClick={() => setNotice('')}>Dismiss</button>
        </div>
      )}

      {error && !open && <div className="alert error">{error}</div>}

      <section className="panel table-panel">
        {type === 'purchases' && (
          <div className="filter-bar history-filter">
            <label>
              From
              <input
                type="date"
                value={historyFilters.start_date}
                onChange={e => setHistoryFilters(p => ({
                  ...p,
                  start_date: e.target.value
                }))}
              />
            </label>

            <label>
              To
              <input
                type="date"
                value={historyFilters.end_date}
                onChange={e => setHistoryFilters(p => ({
                  ...p,
                  end_date: e.target.value
                }))}
              />
            </label>

            <label>
              Equipment
              <select
                value={historyFilters.equipment_id}
                onChange={e => setHistoryFilters(p => ({
                  ...p,
                  equipment_id: e.target.value
                }))}
              >
                <option value="">All equipment</option>
                {meta.equipment.map(x => (
                  <option key={x.id} value={x.id}>{x.name}</option>
                ))}
              </select>
            </label>

            <button className="primary-btn" onClick={load}>
              Filter history
            </button>
          </div>
        )}

        <div className="table-toolbar">
          <div className="search-box">
            <Search size={17} />
            <input
              placeholder="Search records…"
              value={search}
              onChange={e => setSearch(e.target.value)}
            />
          </div>

          <button className="secondary-btn" onClick={load}>
            <RefreshCw size={15} /> Refresh
          </button>
        </div>

        {busy ? <Loading /> : <RecordsTable type={type} rows={filtered} />}
      </section>

      {open && (
        <Modal
          title={`New ${cfg.title.slice(0, -1)} record`}
          onClose={() => setOpen(false)}
        >
          <form className="record-form" onSubmit={submit}>
            <div className="form-grid">
              {cfg.fields.map(([key, label, kind]) => (
                <label
                  className={kind === 'textarea' ? 'span-2' : ''}
                  key={key}
                >
                  {label}

                  {[
                    'base',
                    'base_source',
                    'base_destination',
                    'equipment'
                  ].includes(kind) ? (
                    <select
                      required
                      value={form[key] || ''}
                      onChange={e => set(key, e.target.value)}
                    >
                      <option value="">Select {label.toLowerCase()}</option>

                      {(kind === 'equipment'
                        ? meta.equipment
                        : (
                          ['base_source', 'base'].includes(kind) &&
                          user?.role !== 'ADMIN'
                        )
                          ? meta.bases.filter(b => b.id === user?.base_id)
                          : meta.bases
                      ).map(x => (
                        <option key={x.id} value={x.id}>{x.name}</option>
                      ))}
                    </select>
                  ) : kind === 'textarea' ? (
                    <textarea
                      rows="3"
                      value={form[key] || ''}
                      onChange={e => set(key, e.target.value)}
                    />
                  ) : (
                    <input
                      type={kind}
                      min={kind === 'number' ? 1 : undefined}
                      required={[
                        'quantity',
                        'date',
                        'reason',
                        'personnel_id',
                        'personnel_name'
                      ].includes(key)}
                      value={form[key] || ''}
                      onChange={e => set(key, e.target.value)}
                    />
                  )}
                </label>
              ))}
            </div>

            {error && <div className="alert error">{error}</div>}

            <div className="form-actions">
              <button
                type="button"
                className="secondary-btn"
                onClick={() => setOpen(false)}
              >
                Cancel
              </button>
              <button className="primary-btn" disabled={saving}>
                {saving ? 'Saving…' : 'Save record'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </>
  )
}

/* ================= RECORDS TABLE ================= */

function RecordsTable({ type, rows }) {
  if (!rows.length) return <Empty />

  const cols = type === 'purchases'
    ? [
      ['date', 'Date'],
      ['base', 'Base'],
      ['equipment', 'Equipment'],
      ['quantity', 'Quantity'],
      ['reference', 'Reference']
    ]
    : type === 'transfers'
      ? [
        ['date', 'Date'],
        ['source', 'From'],
        ['destination', 'To'],
        ['equipment', 'Equipment'],
        ['quantity', 'Quantity'],
        ['reference', 'Reference']
      ]
      : type === 'assignments'
        ? [
          ['date', 'Date'],
          ['base', 'Base'],
          ['personnel_name', 'Personnel'],
          ['personnel_id', 'Personnel ID'],
          ['equipment', 'Equipment'],
          ['quantity', 'Quantity'],
          ['status', 'Status']
        ]
        : [
          ['date', 'Date'],
          ['base', 'Base'],
          ['equipment', 'Equipment'],
          ['quantity', 'Quantity'],
          ['reason', 'Reason'],
          ['reference', 'Reference']
        ]

  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            {cols.map(c => <th key={c[0]}>{c[1]}</th>)}
            {type === 'assignments' && <th>Action</th>}
          </tr>
        </thead>

        <tbody>
          {rows.map(r => (
            <tr key={r.id}>
              {cols.map(c => (
                <td key={c[0]}>
                  {c[0] === 'status'
                    ? (
                      <span className={`status ${
                        r.status === 'ACTIVE' ? 'active-status' : 'closed-status'
                      }`}>
                        {r[c[0]]}
                      </span>
                    )
                    : r[c[0]] ?? '—'}
                </td>
              ))}

              {type === 'assignments' && (
                <td>{r.status === 'ACTIVE' && <ReturnButton row={r} />}</td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

/* ================= RETURN BUTTON ================= */

function ReturnButton({ row }) {
  const [busy, setBusy] = useState(false)

  async function ret() {
    setBusy(true)

    try {
      await api.put(`/assignments/${row.id}`, {
        status: 'RETURNED',
        return_date: new Date().toISOString().slice(0, 10)
      })

      window.location.reload()
    } catch (err) {
      alert(err.response?.data?.error || 'Unable to update assignment')
    } finally {
      setBusy(false)
    }
  }

  return (
    <button className="small-btn" disabled={busy} onClick={ret}>
      {busy ? 'Processing...' : 'Mark returned'}
    </button>
  )
}

/* ================= EMPTY STATE ================= */

function Empty() {
  return (
    <div className="empty-state">
      <Package size={28} />
      <strong>No records found</strong>
      <span>Records will appear here after they are created.</span>
    </div>
  )
}

/* ================= INVENTORY TABLE ================= */

function InventoryTable({ rows }) {
  if (!rows.length) return <Empty />

  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            {[
              'Base', 'Equipment', 'Category', 'Opening', 'Purchases',
              'Transfer In', 'Transfer Out', 'Expended', 'Closing',
              'Assigned', 'Available'
            ].map(x => <th key={x}>{x}</th>)}
          </tr>
        </thead>

        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              <td>{r.base}</td>
              <td>{r.equipment}</td>
              <td>{r.category}</td>
              <td>{r.opening_balance}</td>
              <td>{r.purchases}</td>
              <td>{r.transfer_in}</td>
              <td>{r.transfer_out}</td>
              <td>{r.expended}</td>
              <td><b>{r.closing_balance}</b></td>
              <td>{r.assigned}</td>
              <td><span className="available-pill">{r.available}</span></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

/* ================= INVENTORY ================= */

function Inventory() {
  const [rows, setRows] = useState([])
  const [search, setSearch] = useState('')
  const [busy, setBusy] = useState(true)
  const [error, setError] = useState('')

  async function load() {
    setBusy(true)

    try {
      const r = await api.get('/inventory')
      setRows(r.data.items || [])
      setError('')
    } catch (e) {
      setError(e.response?.data?.error || 'Unable to load inventory')
    } finally {
      setBusy(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const filtered = rows.filter(r =>
    `${r.base} ${r.equipment} ${r.category}`
      .toLowerCase()
      .includes(search.toLowerCase())
  )

  function exportCsv() {
    const cols = [
      'base',
      'equipment',
      'category',
      'opening_balance',
      'purchases',
      'transfer_in',
      'transfer_out',
      'expended',
      'closing_balance',
      'assigned',
      'available'
    ]

    const csv = [
      cols.join(','),
      ...filtered.map(r =>
        cols.map(k => JSON.stringify(r[k] ?? '')).join(',')
      )
    ].join('\n')

    const a = document.createElement('a')
    const url = URL.createObjectURL(
      new Blob([csv], { type: 'text/csv' })
    )

    a.href = url
    a.download = 'miltrack-inventory.csv'
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <>
      <PageHeading
        title="Inventory"
        subtitle="Current balances and availability across accessible bases."
        action={
          <button className="secondary-btn" onClick={exportCsv}>
            <Download size={16} /> Export CSV
          </button>
        }
      />

      {error && <div className="alert error">{error}</div>}

      <section className="panel table-panel">
        <div className="table-toolbar">
          <div className="search-box">
            <Search size={17} />
            <input
              placeholder="Search base or equipment…"
              value={search}
              onChange={e => setSearch(e.target.value)}
            />
          </div>

          <button className="secondary-btn" onClick={load}>
            <RefreshCw size={15} /> Refresh
          </button>
        </div>

        {busy ? <Loading /> : <InventoryTable rows={filtered} />}
      </section>
    </>
  )
}
/* ================= AUDIT LOGS ================= */

function AuditLogs() {
  const [rows, setRows] = useState([])
  const [busy, setBusy] = useState(true)
  const [error, setError] = useState('')

  async function load() {
    setBusy(true)

    try {
      const r = await api.get('/audit-logs')
      setRows(r.data.items || [])
      setError('')
    } catch (e) {
      setError(e.response?.data?.error || 'Unable to load audit logs')
    } finally {
      setBusy(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  return (
    <>
      <PageHeading
        title="Audit Logs"
        subtitle="A traceable record of transactions and account activity."
        action={
          <button className="secondary-btn" onClick={load}>
            <RefreshCw size={15} /> Refresh
          </button>
        }
      />

      {error && <div className="alert error">{error}</div>}

      {busy ? <Loading /> : (
        <section className="panel table-panel">
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  {[
                    'Timestamp',
                    'User',
                    'Role',
                    'Action',
                    'Module',
                    'Record',
                    'Base',
                    'Details'
                  ].map(x => <th key={x}>{x}</th>)}
                </tr>
              </thead>

              <tbody>
                {rows.map(r => (
                  <tr key={r.id}>
                    <td>{new Date(r.timestamp).toLocaleString()}</td>
                    <td>{r.user}</td>
                    <td>{r.role}</td>
                    <td>{r.action}</td>
                    <td>{r.module}</td>
                    <td>{r.record_id || '—'}</td>
                    <td>{r.base || '—'}</td>
                    <td><code>{JSON.stringify(r.details)}</code></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {!rows.length && <Empty />}
        </section>
      )}
    </>
  )
}

/* ================= USER MANAGEMENT ================= */

function UsersPage() {
  const [rows, setRows] = useState([])
  const [pending, setPending] = useState([])
  const [meta, setMeta] = useState({ bases: [] })

  const [open, setOpen] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)
  const [saving, setSaving] = useState(false)

  const [form, setForm] = useState({
    role: 'BASE_COMMANDER'
  })

  const [approval, setApproval] = useState({})

  async function load() {
    setBusy(true)
    setError('')

    try {
      const [u, p, m] = await Promise.all([
        api.get('/users'),
        api.get('/users/pending'),
        api.get('/meta')
      ])

      setRows(u.data.items || [])
      setPending(p.data.items || [])
      setMeta(m.data)
    } catch (e) {
      setError(e.response?.data?.error || 'Unable to load users')
    } finally {
      setBusy(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  function updateApproval(id, key, value) {
    setApproval(previous => ({
      ...previous,
      [id]: {
        ...(previous[id] || {}),
        [key]: value
      }
    }))
  }

  async function approveUser(u) {
    const selected = approval[u.id] || {}

    if (!u.email_verified) {
      setError('This user must verify their email before approval.')
      return
    }

    if (!['BASE_COMMANDER', 'LOGISTICS_OFFICER'].includes(selected.role)) {
      setError(`Select a valid role for ${u.name}.`)
      return
    }

    if (!selected.base_id) {
      setError('Select a base before approving this account.')
      return
    }

    setError('')
    setNotice('')

    try {
      await api.post(`/users/${u.id}/approve`, {
        role: selected.role,
        base_id: Number(selected.base_id)
      })

      setNotice(`${u.name} has been approved successfully.`)

      setApproval(previous => {
        const next = { ...previous }
        delete next[u.id]
        return next
      })

      await load()
    } catch (e) {
      setError(e.response?.data?.error || 'Unable to approve user')
    }
  }

  async function rejectUser(u) {
    const confirmed = window.confirm(
      `Are you sure you want to reject the registration for ${u.name}?`
    )

    if (!confirmed) return

    setError('')
    setNotice('')

    try {
      await api.post(`/users/${u.id}/reject`)

      setNotice(`${u.name}'s registration has been rejected.`)
      await load()
    } catch (e) {
      setError(e.response?.data?.error || 'Unable to reject user')
    }
  }

  async function submit(e) {
    e.preventDefault()
    setError('')
    setNotice('')
    setSaving(true)

    try {
      await api.post('/users', {
        ...form,
        base_id: form.base_id ? Number(form.base_id) : null
      })

      setOpen(false)
      setForm({ role: 'BASE_COMMANDER' })
      setNotice('User created successfully.')
      await load()
    } catch (e) {
      setError(e.response?.data?.error || 'Unable to create user')
    } finally {
      setSaving(false)
    }
  }

  async function toggle(u) {
    setError('')
    setNotice('')

    try {
      await api.put(`/users/${u.id}`, {
        active: !u.active
      })

      setNotice(`Account ${u.active ? 'disabled' : 'enabled'} successfully.`)
      await load()
    } catch (e) {
      setError(e.response?.data?.error || 'Unable to update user')
    }
  }

  return (
    <>
      <PageHeading
        title="User Management"
        subtitle="Review registrations, approve personnel and manage system access."
        action={
          <button
            className="primary-btn"
            onClick={() => {
              setError('')
              setOpen(true)
            }}
          >
            <Plus size={16} /> Add user
          </button>
        }
      />

      {error && <div className="alert error">{error}</div>}

      {notice && (
        <div className="alert success">
          <CheckCircle2 size={16} />
          {notice}
          <button onClick={() => setNotice('')}>Dismiss</button>
        </div>
      )}

      {/* PENDING REGISTRATIONS */}

      <section className="panel table-panel">
        <div className="panel-head">
          <div>
            <h3>Pending registrations</h3>
            <p>Verify email status, assign a role and base, then approve.</p>
          </div>

          <span className="status">
            {pending.length} pending
          </span>
        </div>

        {busy ? (
          <Loading />
        ) : pending.length === 0 ? (
          <Empty />
        ) : (
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Email verification</th>
                  <th>Assign role</th>
                  <th>Assign base</th>
                  <th>Actions</th>
                </tr>
              </thead>

              <tbody>
                {pending.map(u => {
                  const selected = approval[u.id] || {}

                  return (
                    <tr key={u.id}>
                      <td>{u.name}</td>
                      <td>{u.email}</td>

                      <td>
                        {u.email_verified ? (
                          <span className="status active-status">
                            Verified
                          </span>
                        ) : (
                          <span className="status closed-status">
                            Not verified
                          </span>
                        )}
                      </td>

                      <td>
                        <select
                          value={selected.role || ''}
                          onChange={e =>
                            updateApproval(u.id, 'role', e.target.value)
                          }
                        >
                          <option value="">Select role</option>
                          <option value="BASE_COMMANDER">
                            BASE COMMANDER
                          </option>
                          <option value="LOGISTICS_OFFICER">
                            LOGISTICS OFFICER
                          </option>
                        </select>
                      </td>

                      <td>
                        <select
                          value={selected.base_id || ''}
                          onChange={e =>
                            updateApproval(u.id, 'base_id', e.target.value)
                          }
                        >
                          <option value="">Select base</option>

                          {meta.bases.map(b => (
                            <option key={b.id} value={b.id}>
                              {b.name}
                            </option>
                          ))}
                        </select>
                      </td>

                      <td>
                        <div style={{ display: 'flex', gap: 7 }}>
                          <button
                            className="small-btn"
                            disabled={!u.email_verified}
                            onClick={() => approveUser(u)}
                          >
                            Approve
                          </button>

                          <button
                            className="small-btn"
                            onClick={() => rejectUser(u)}
                          >
                            Reject
                          </button>
                        </div>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* APPROVED AND EXISTING USERS */}

      <section className="panel table-panel" style={{ marginTop: 22 }}>
        <div className="panel-head">
          <div>
            <h3>System users</h3>
            <p>Manage approved accounts and assigned base access.</p>
          </div>

          <button className="secondary-btn" onClick={load}>
            <RefreshCw size={15} /> Refresh
          </button>
        </div>

        {busy ? (
          <Loading />
        ) : (
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Role</th>
                  <th>Base</th>
                  <th>Approval</th>
                  <th>Email</th>
                  <th>Account</th>
                  <th>Action</th>
                </tr>
              </thead>

              <tbody>
                {rows.map(u => (
                  <tr key={u.id}>
                    <td>{u.name}</td>
                    <td>{u.email}</td>
                    <td>{u.role || 'Unassigned'}</td>
                    <td>{u.base || 'All bases'}</td>
                    <td>{u.status || 'APPROVED'}</td>
                    <td>
                      {u.email_verified ? 'Verified' : 'Not verified'}
                    </td>
                    <td>{u.active ? 'Active' : 'Disabled'}</td>
                    <td>
                      <button
                        className="small-btn"
                        disabled={u.status === 'PENDING'}
                        onClick={() => toggle(u)}
                      >
                        {u.active ? 'Disable' : 'Enable'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {!busy && !rows.length && <Empty />}
      </section>

      {/* ADMIN-CREATED USER */}

      {open && (
        <Modal
          title="Create user"
          onClose={() => setOpen(false)}
        >
          <form className="record-form" onSubmit={submit}>
            <div className="form-grid">
              <label>
                Name
                <input
                  required
                  value={form.name || ''}
                  onChange={e =>
                    setForm({ ...form, name: e.target.value })
                  }
                />
              </label>

              <label>
                Email
                <input
                  required
                  type="email"
                  value={form.email || ''}
                  onChange={e =>
                    setForm({ ...form, email: e.target.value })
                  }
                />
              </label>

              <label>
                Password
                <input
                  required
                  minLength="10"
                  type="password"
                  value={form.password || ''}
                  onChange={e =>
                    setForm({ ...form, password: e.target.value })
                  }
                />
              </label>

              <label>
                Role
                <select
                  value={form.role}
                  onChange={e =>
                    setForm({ ...form, role: e.target.value })
                  }
                >
                  <option value="BASE_COMMANDER">BASE COMMANDER</option>
                  <option value="LOGISTICS_OFFICER">LOGISTICS OFFICER</option>
                  <option value="ADMIN">ADMIN</option>
                </select>
              </label>

              <label>
                Assigned base
                <select
                  value={form.base_id || ''}
                  onChange={e =>
                    setForm({ ...form, base_id: e.target.value })
                  }
                >
                  <option value="">No base / Admin</option>

                  {meta.bases.map(b => (
                    <option key={b.id} value={b.id}>
                      {b.name}
                    </option>
                  ))}
                </select>
              </label>
            </div>

            {error && <div className="alert error">{error}</div>}

            <div className="form-actions">
              <button
                type="button"
                className="secondary-btn"
                onClick={() => setOpen(false)}
              >
                Cancel
              </button>

              <button className="primary-btn" disabled={saving}>
                {saving ? 'Creating...' : 'Create account'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </>
  )
}

export default App
