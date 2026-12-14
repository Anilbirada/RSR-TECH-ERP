import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { UserPlus } from 'lucide-react';
import { apiFetch } from '../lib/api';
import { useAuthStore } from '../store/authStore';

export const AdminPage: React.FC = () => {
  const [tab, setTab] = useState<'users' | 'roles' | 'audit'>('users');
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [msg, setMsg] = useState<string | null>(null);
  const { accessToken, activeCompanyId } = useAuthStore();
  const qc = useQueryClient();

  const createUser = useMutation({
    mutationFn: () =>
      apiFetch('/api/v1/admin/users', {
        method: 'POST',
        token: accessToken,
        body: JSON.stringify({
          full_name: fullName.trim(),
          email: email.trim(),
          password,
          default_company_id: activeCompanyId,
        }),
      }),
    onSuccess: () => {
      setFullName('');
      setEmail('');
      setPassword('');
      setMsg('User created and saved to MySQL.');
      qc.invalidateQueries({ queryKey: ['admin', 'users'] });
    },
    onError: (e: unknown) => setMsg(e instanceof Error ? e.message : 'Failed to create user.'),
  });

  const usersQ = useQuery({
    queryKey: ['admin', 'users'],
    queryFn: () =>
      apiFetch<Array<{ id: number; email: string; full_name: string; is_active: boolean; mfa_enabled: boolean }>>(
        '/api/v1/admin/users',
        { token: accessToken }
      ),
    enabled: !!accessToken,
  });

  const rolesQ = useQuery({
    queryKey: ['admin', 'roles'],
    queryFn: () =>
      apiFetch<Array<{ id: number; code: string; name: string; permissions: string[] }>>('/api/v1/admin/roles', {
        token: accessToken,
      }),
    enabled: !!accessToken,
  });

  const auditQ = useQuery({
    queryKey: ['admin', 'audit'],
    queryFn: () =>
      apiFetch<Array<{ id: number; module_name: string; entity_type: string; action: string; created_at: string }>>(
        '/api/v1/admin/audit-logs',
        { token: accessToken }
      ),
    enabled: !!accessToken,
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
          Administration & Granular RBAC
        </h1>
        <p className="mt-1 text-sm font-medium text-slate-500">
          Tenant users, hierarchical roles, permission matrices, and immutable audit logs.
        </p>
      </div>

      <div className="flex gap-2 border-b border-slate-200 dark:border-slate-800">
        {(['users', 'roles', 'audit'] as const).map((k) => (
          <button
            key={k}
            onClick={() => setTab(k)}
            className={`border-b-2 px-4 py-3 text-sm font-bold capitalize ${
              tab === k ? 'border-blue-600 text-blue-600' : 'border-transparent text-slate-500'
            }`}
          >
            {k === 'audit' ? 'Audit Logs' : k}
          </button>
        ))}
      </div>

      {tab === 'users' && (
        <div className="space-y-4">
          {msg && (
            <div className="rounded-xl border border-blue-200 bg-blue-50 px-4 py-2.5 text-xs font-bold text-blue-800">
              {msg}
            </div>
          )}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              createUser.mutate();
            }}
            className="flex flex-wrap gap-3 rounded-2xl border border-slate-200 bg-slate-50/70 p-4 dark:border-slate-800 dark:bg-slate-900"
          >
            <input
              required
              placeholder="Full Name *"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="flex-1 rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold dark:border-slate-700 dark:bg-slate-800"
            />
            <input
              required
              type="email"
              placeholder="Work Email *"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="flex-1 rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold dark:border-slate-700 dark:bg-slate-800"
            />
            <input
              required
              minLength={10}
              type="password"
              placeholder="Password (min 10 chars) *"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-56 rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold dark:border-slate-700 dark:bg-slate-800"
            />
            <button
              type="submit"
              disabled={createUser.isPending}
              className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 px-4 py-2 text-sm font-bold text-white"
            >
              <UserPlus className="h-4 w-4" /> Add User
            </button>
          </form>
          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
              <tr>
                <th className="px-5 py-3.5">Full Name</th>
                <th className="px-5 py-3.5">Email</th>
                <th className="px-5 py-3.5">MFA</th>
                <th className="px-5 py-3.5">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(usersQ.data?.data ?? []).map((u) => (
                <tr key={u.id}>
                  <td className="px-5 py-3.5 font-bold">{u.full_name}</td>
                  <td className="px-5 py-3.5 font-mono text-xs">{u.email}</td>
                  <td className="px-5 py-3.5">{u.mfa_enabled ? 'Enabled' : 'Off'}</td>
                  <td className="px-5 py-3.5">
                    <span className="rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-bold text-emerald-700">
                      {u.is_active ? 'ACTIVE' : 'INACTIVE'}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        </div>
      )}

      {tab === 'roles' && (
        <div className="grid gap-4 md:grid-cols-2">
          {(rolesQ.data?.data ?? []).map((r) => (
            <div key={r.id} className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <div className="font-display text-lg font-extrabold">{r.name}</div>
              <div className="font-mono text-xs font-bold text-blue-600">{r.code}</div>
              <div className="mt-3 flex flex-wrap gap-1.5">
                {r.permissions.map((p) => (
                  <span key={p} className="rounded-lg bg-slate-100 px-2 py-1 font-mono text-xs font-semibold dark:bg-slate-800">
                    {p}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === 'audit' && (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
              <tr>
                <th className="px-5 py-3.5">Timestamp (UTC)</th>
                <th className="px-5 py-3.5">Module</th>
                <th className="px-5 py-3.5">Entity</th>
                <th className="px-5 py-3.5">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(auditQ.data?.data ?? []).map((a) => (
                <tr key={a.id}>
                  <td className="px-5 py-3.5 font-mono text-xs text-slate-500">{a.created_at}</td>
                  <td className="px-5 py-3.5 font-semibold">{a.module_name}</td>
                  <td className="px-5 py-3.5 font-mono text-xs">{a.entity_type}</td>
                  <td className="px-5 py-3.5 font-bold text-indigo-600">{a.action}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
