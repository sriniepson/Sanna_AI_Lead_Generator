import { useState } from 'react'
import { Loader2, ShieldCheck, Sparkles, UserCheck } from 'lucide-react'
import { api, setToken, type AuthUser } from './api'

export default function Login({ onSuccess }: { onSuccess: (u: AuthUser) => void }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')

  const submit = async (e?: React.FormEvent, overrideEmail?: string, overridePwd?: string) => {
    e?.preventDefault()
    const em = (overrideEmail ?? email).trim()
    const pw = overridePwd ?? password
    if (!em || !pw) return setErr('Please enter your email and password')
    setBusy(true); setErr('')
    try {
      const res = await api.login(em, pw)
      setToken(res.token)
      onSuccess(res.user)
    } catch (ex) {
      setErr((ex as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="min-h-screen bg-[#E6E8EC] flex items-center justify-center p-4 sm:p-8">
      <div className="w-full max-w-[1040px] rounded-[20px] bg-white p-3.5 shadow-[0_24px_60px_-15px_rgba(15,23,42,0.12)] grid md:grid-cols-[46%_54%]">
        {/* Left Visual Panel */}
        <div className="relative overflow-hidden rounded-[14px] bg-gradient-to-br from-[#F7F9FC] via-[#EFF4FB] to-[#E6EEFA] p-7 flex flex-col justify-between min-h-[540px]">
          {/* Abstract Frosted Blue Orbs */}
          <div className="pointer-events-none absolute -top-24 -left-24 h-80 w-80 rounded-full bg-white/80 blur-xl" />
          <div className="pointer-events-none absolute right-[-36px] top-[34%] h-44 w-44 rounded-full bg-[radial-gradient(circle_at_35%_35%,#93C5FD,#3B82F6_65%,#1D4ED8)] opacity-85 shadow-2xl" />
          <div className="pointer-events-none absolute right-[10%] top-[24%] h-72 w-72 rounded-full border border-white/80 bg-white/35 backdrop-blur-2xl" />
          <div className="pointer-events-none absolute -left-10 bottom-[26%] h-24 w-24 rounded-full bg-[radial-gradient(circle_at_30%_30%,#60A5FA,#2563EB)] opacity-85" />
          <div className="pointer-events-none absolute left-[12%] bottom-[16%] h-64 w-64 rounded-full border border-white/70 bg-white/30 backdrop-blur-xl" />

          {/* Top Brand */}
          <div className="relative z-10 flex items-center gap-2">
            <div className="grid h-6 w-6 place-items-center rounded-md bg-slate-900 text-white">
              <Sparkles size={13} />
            </div>
            <span className="text-[14px] font-semibold tracking-tight text-slate-900">Sanna Leads</span>
          </div>

          {/* Bottom Copy & Glass Card */}
          <div className="relative z-10 space-y-5 pt-24">
            <div>
              <h2 className="text-[20px] font-semibold tracking-tight text-slate-900 leading-snug">
                Turn public signals into qualified sales leads
              </h2>
              <p className="mt-2.5 text-[12.5px] leading-relaxed text-slate-600">
                Pan-India &amp; global B2B discovery in one workspace.<br />
                5-channel outreach: Email, WhatsApp, Call, Social &amp; Web.<br />
                Your team pipeline stays private and under your control.
              </p>
            </div>

            <div className="flex items-center gap-3 rounded-xl border border-white/90 bg-white/60 px-3.5 py-2.5 backdrop-blur-md shadow-xs">
              <div className="flex -space-x-2 shrink-0">
                <div className="grid h-7 w-7 place-items-center rounded-full border-2 border-white bg-slate-900 text-[10px] font-semibold text-white">AD</div>
                <div className="grid h-7 w-7 place-items-center rounded-full border-2 border-white bg-blue-600 text-[10px] font-semibold text-white">SM</div>
                <div className="grid h-7 w-7 place-items-center rounded-full border-2 border-white bg-emerald-600 text-[10px] font-semibold text-white">SR</div>
              </div>
              <div className="min-w-0 leading-tight">
                <div className="text-[12px] font-semibold text-slate-900">Admin &amp; Sales Rep Access</div>
                <div className="text-[11px] text-slate-500 truncate">Verify leads, score fit, and connect across 5 channels.</div>
              </div>
            </div>
          </div>
        </div>

        {/* Right Form Panel */}
        <div className="flex flex-col items-center justify-center px-6 py-10 sm:px-14">
          <div className="w-full max-w-[330px]">
            <div className="flex flex-col items-center text-center">
              <div className="grid h-8 w-8 place-items-center rounded-lg bg-slate-900 text-white shadow-xs">
                <Sparkles size={15} />
              </div>
              <h1 className="mt-3.5 text-[22px] font-semibold tracking-tight text-slate-900">Welcome to Sanna Leads</h1>
              <p className="mt-1 text-[13px] text-slate-500">Sign in to your workspace to get started</p>
            </div>

            <div className="mt-6 space-y-2.5">
              <button
                type="button"
                disabled={busy}
                onClick={() => { setEmail('admin@sannainnovations.com'); setPassword('admin123'); submit(undefined, 'admin@sannainnovations.com', 'admin123') }}
                className="flex h-10 w-full items-center justify-center gap-2 rounded-lg bg-[#F3F4F6] text-[13px] font-medium text-slate-800 hover:bg-[#EAECEF] transition-colors disabled:opacity-50"
              >
                <ShieldCheck size={15} className="text-slate-700" /> Sign in as Admin
              </button>
              <button
                type="button"
                disabled={busy}
                onClick={() => { setEmail('sales@sannainnovations.com'); setPassword('sales123'); submit(undefined, 'sales@sannainnovations.com', 'sales123') }}
                className="flex h-10 w-full items-center justify-center gap-2 rounded-lg bg-[#F3F4F6] text-[13px] font-medium text-slate-800 hover:bg-[#EAECEF] transition-colors disabled:opacity-50"
              >
                <UserCheck size={15} className="text-slate-700" /> Sign in as Sales Rep
              </button>
            </div>

            <div className="my-5 flex items-center gap-3 text-[11px] text-slate-400">
              <div className="h-px flex-1 bg-slate-200" />
              <span>Or</span>
              <div className="h-px flex-1 bg-slate-200" />
            </div>

            <form onSubmit={submit} className="space-y-3.5">
              <div>
                <label className="block text-[12px] font-medium text-slate-700 mb-1">Email</label>
                <input
                  type="email"
                  value={email}
                  onChange={e => setEmail(e.target.value)}
                  placeholder="Enter your email"
                  className="h-10 w-full rounded-lg border border-slate-200 bg-white px-3 text-[13px] text-slate-900 outline-none placeholder:text-slate-400 focus:border-slate-400 focus:ring-2 focus:ring-slate-900/5"
                />
              </div>
              <div>
                <label className="block text-[12px] font-medium text-slate-700 mb-1">Password</label>
                <input
                  type="password"
                  value={password}
                  onChange={e => setPassword(e.target.value)}
                  placeholder="Enter your password"
                  className="h-10 w-full rounded-lg border border-slate-200 bg-white px-3 text-[13px] text-slate-900 outline-none placeholder:text-slate-400 focus:border-slate-400 focus:ring-2 focus:ring-slate-900/5"
                />
              </div>

              {err && <p className="rounded-lg bg-rose-50 px-3 py-2 text-[12px] text-rose-600">{err}</p>}

              <button
                type="submit"
                disabled={busy}
                className="mt-1 flex h-10 w-full items-center justify-center gap-2 rounded-lg bg-gradient-to-b from-[#2C3038] to-[#0B0D11] text-[13px] font-medium text-white shadow-sm hover:from-[#383D47] hover:to-[#13171E] disabled:opacity-60"
              >
                {busy && <Loader2 size={14} className="animate-spin" />}
                Sign in to workspace
              </button>
            </form>

            <p className="mt-5 text-center text-[11px] leading-relaxed text-slate-400">
              Internal access for Sanna Innovations team.<br />
              Default demo: <span className="text-slate-500">admin123</span> / <span className="text-slate-500">sales123</span>
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
