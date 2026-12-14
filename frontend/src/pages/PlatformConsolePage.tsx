import React from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { LogOut, Shield } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { apiFetch } from '../lib/api';
import { useAuthStore } from '../store/authStore';

export const PlatformConsolePage: React.FC = () => {
  const { accessToken, userName, logout } = useAuthStore();
  const navigate = useNavigate();
  const qc = useQueryClient();

  const dashQ = useQuery({
    queryKey: ['platform', 'dashboard'],
    queryFn: () =>
      apiFetch<{
        total_tenants: number;
        active_tenants: number;
        trial_tenants: number;
        suspended_tenants: number;
        new_demo_requests: number;
        active_subscriptions: number;
      }>('/api/v1/platform/dashboard', { token: accessToken }),
    enabled: !!accessToken,
  });

  const tenantsQ = useQuery({
    queryKey: ['platform', 'tenants'],
    queryFn: () =>
      apiFetch<Array<{ id: number; slug: string; name: string; status: string; isolation_mode: string; primary_email: string }>>(
        '/api/v1/platform/tenants',
        { token: accessToken }
      ),
    enabled: !!accessToken,
  });

  const toggleStatus = useMutation({
    mutationFn: ({ id, action }: { id: number; action: 'activate' | 'suspend' }) =>
      apiFetch(`/api/v1/platform/tenants/${id}/${action}`, { method: 'POST', token: accessToken }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['platform'] });
    },
  });

  const stats = dashQ.data?.data;

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950">
      <header className="flex h-16 items-center justify-between bg-gradient-to-r from-indigo-900 via-violet-900 to-slate-900 px-6 text-white shadow">
        <div className="flex items-center gap-3">
          <Shield className="h-6 w-6 text-violet-300" />
          <span className="font-display text-lg font-extrabold tracking-tight">RSR TECH ERP — PLATFORM CONSOLE</span>
        </div>
        <div className="flex items-center gap-4">
          <span className="text-sm font-semibold text-violet-200">{userName}</span>
          <button
            onClick={() => {
              logout();
              navigate('/login');
            }}
            className="flex items-center gap-1.5 rounded-xl bg-white/10 px-3 py-1.5 text-xs font-bold hover:bg-white/20"
          >
            <LogOut className="h-3.5 w-3.5" /> Logout
          </button>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-6 p-6">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[
            ['Total Tenants', stats?.total_tenants ?? 0, 'from-blue-600 to-indigo-600'],
            ['Active Tenants', stats?.active_tenants ?? 0, 'from-emerald-600 to-teal-500'],
            ['Trial Tenants', stats?.trial_tenants ?? 0, 'from-amber-500 to-orange-500'],
            ['New Demo Requests', stats?.new_demo_requests ?? 0, 'from-violet-600 to-purple-500'],
          ].map(([label, val, grad]) => (
            <div key={String(label)} className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
              <div className={`h-1.5 bg-gradient-to-r ${grad}`} />
              <div className="p-5">
                <div className="text-xs font-bold uppercase text-slate-500">{label}</div>
                <div className="mt-2 font-display text-3xl font-extrabold tabular-nums">{val}</div>
              </div>
            </div>
          ))}
        </div>

        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <div className="border-b border-slate-200 px-5 py-4 font-display text-lg font-extrabold dark:border-slate-800">
            Tenant Directory
          </div>
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
              <tr>
                <th className="px-5 py-3.5">Slug</th>
                <th className="px-5 py-3.5">Tenant Name</th>
                <th className="px-5 py-3.5">Isolation</th>
                <th className="px-5 py-3.5">Status</th>
                <th className="px-5 py-3.5">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(tenantsQ.data?.data ?? []).map((t) => (
                <tr key={t.id}>
                  <td className="px-5 py-3.5 font-mono font-bold text-indigo-600">{t.slug}</td>
                  <td className="px-5 py-3.5 font-semibold">{t.name}</td>
                  <td className="px-5 py-3.5 font-mono text-xs">{t.isolation_mode}</td>
                  <td className="px-5 py-3.5">
                    <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-bold">{t.status}</span>
                  </td>
                  <td className="px-5 py-3.5 space-x-2">
                    <button
                      onClick={() => toggleStatus.mutate({ id: t.id, action: 'activate' })}
                      className="rounded-lg bg-emerald-50 px-2.5 py-1 text-xs font-bold text-emerald-700 hover:bg-emerald-100"
                    >
                      Activate
                    </button>
                    <button
                      onClick={() => toggleStatus.mutate({ id: t.id, action: 'suspend' })}
                      className="rounded-lg bg-rose-50 px-2.5 py-1 text-xs font-bold text-rose-700 hover:bg-rose-100"
                    >
                      Suspend
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </main>
    </div>
  );
};
