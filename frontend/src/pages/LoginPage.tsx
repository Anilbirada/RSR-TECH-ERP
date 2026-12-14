import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Building2, Lock, Shield } from 'lucide-react';
import { apiFetch } from '../lib/api';
import { useAuthStore, CompanySummary } from '../store/authStore';

export const LoginPage: React.FC = () => {
  const [mode, setMode] = useState<'tenant' | 'platform'>('tenant');
  const [tenantSlug, setTenantSlug] = useState('rsr-global');
  const [email, setEmail] = useState('admin@rsrglobal.com');
  const [password, setPassword] = useState('');
  const [totpCode, setTotpCode] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const navigate = useNavigate();
  const { setTenantSession, setPlatformSession, setCompanies } = useAuthStore();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      if (mode === 'tenant') {
        const res = await apiFetch<{
          access_token: string;
          refresh_token: string;
          tenant: { slug: string; name: string };
          user: { email: string; full_name: string; default_company_id: number | null };
        }>('/api/v1/auth/login', {
          method: 'POST',
          body: JSON.stringify({
            tenant_slug: tenantSlug,
            email,
            password,
            totp_code: totpCode || undefined,
          }),
        });
        setTenantSession({
          accessToken: res.data.access_token,
          refreshToken: res.data.refresh_token,
          tenantSlug: res.data.tenant.slug,
          tenantName: res.data.tenant.name,
          userEmail: res.data.user.email,
          userName: res.data.user.full_name,
          defaultCompanyId: res.data.user.default_company_id,
        });
        const me = await apiFetch<{ companies: CompanySummary[]; active_company_id: number | null }>('/api/v1/auth/me', {
          token: res.data.access_token,
        });
        setCompanies(me.data.companies, me.data.active_company_id);
        navigate('/app/organisation');
      } else {
        const res = await apiFetch<{
          access_token: string;
          admin: { email: string; full_name: string };
        }>('/api/v1/platform/auth/login', {
          method: 'POST',
          body: JSON.stringify({ email, password }),
        });
        setPlatformSession({
          accessToken: res.data.access_token,
          email: res.data.admin.email,
          fullName: res.data.admin.full_name,
        });
        navigate('/platform');
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Authentication failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-slate-50 via-white to-indigo-50 p-6 dark:from-slate-950 dark:via-slate-900 dark:to-indigo-950">
      <div className="w-full max-w-md rounded-3xl border border-slate-200 bg-white p-8 shadow-xl shadow-blue-900/5 dark:border-slate-800 dark:bg-slate-900">
        <div className="mb-6 flex items-center gap-3">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-blue-600 to-indigo-600 font-display text-lg font-extrabold text-white shadow-md">
            RSR
          </div>
          <div>
            <h1 className="font-display text-2xl font-extrabold tracking-tight text-slate-900 dark:text-white">
              RSR TECH ERP
            </h1>
            <p className="text-xs font-semibold text-slate-500">Enterprise ERP + CRM Platform</p>
          </div>
        </div>

        <div className="mb-6 grid grid-cols-2 gap-2 rounded-2xl bg-slate-100 p-1 dark:bg-slate-800">
          <button
            type="button"
            onClick={() => {
              setMode('tenant');
              setEmail('admin@rsrglobal.com');
            }}
            className={`flex items-center justify-center gap-2 rounded-xl py-2.5 text-sm font-bold transition ${
              mode === 'tenant'
                ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow-sm'
                : 'text-slate-600 dark:text-slate-300'
            }`}
          >
            <Building2 className="h-4 w-4" />
            Tenant ERP
          </button>
          <button
            type="button"
            onClick={() => {
              setMode('platform');
              setEmail('superadmin@rsrtech.com');
            }}
            className={`flex items-center justify-center gap-2 rounded-xl py-2.5 text-sm font-bold transition ${
              mode === 'platform'
                ? 'bg-gradient-to-r from-violet-600 to-indigo-600 text-white shadow-sm'
                : 'text-slate-600 dark:text-slate-300'
            }`}
          >
            <Shield className="h-4 w-4" />
            Platform Console
          </button>
        </div>

        {error && (
          <div className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm font-semibold text-rose-700">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          {mode === 'tenant' && (
            <div>
              <label className="mb-1.5 block text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-300">
                Tenant Slug *
              </label>
              <input
                type="text"
                required
                value={tenantSlug}
                onChange={(e) => setTenantSlug(e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm font-semibold text-slate-900 outline-none focus:border-blue-600 dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              />
            </div>
          )}

          <div>
            <label className="mb-1.5 block text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-300">
              Email Address *
            </label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm font-semibold text-slate-900 outline-none focus:border-blue-600 dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-300">
              Password *
            </label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm font-semibold text-slate-900 outline-none focus:border-blue-600 dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            />
          </div>

          {mode === 'tenant' && (
            <div>
              <label className="mb-1.5 block text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-300">
                MFA Code (if enabled)
              </label>
              <input
                type="text"
                value={totpCode}
                onChange={(e) => setTotpCode(e.target.value)}
                placeholder="6-digit authenticator code"
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 font-mono text-sm font-semibold text-slate-900 outline-none focus:border-blue-600 dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              />
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 py-3 text-sm font-extrabold text-white shadow-md transition hover:opacity-95 disabled:opacity-50"
          >
            <Lock className="h-4 w-4" />
            {loading ? 'Authenticating...' : 'Sign In Securely'}
          </button>
        </form>
      </div>
    </div>
  );
};
