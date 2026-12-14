import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Bug, Clock, FolderKanban, Plus, Wallet } from 'lucide-react';
import { apiFetch } from '../lib/api';
import { useAuthStore } from '../store/authStore';

export const ProjectsPage: React.FC = () => {
  const [code, setCode] = useState('');
  const [name, setName] = useState('');
  const [budget, setBudget] = useState('');
  const { accessToken, activeCompanyId } = useAuthStore();
  const qc = useQueryClient();
  const enabled = !!accessToken && !!activeCompanyId;

  const dashQ = useQuery({
    queryKey: ['projects', 'dashboard', activeCompanyId],
    queryFn: () =>
      apiFetch<{
        active_projects: number;
        completed_projects: number;
        total_budget: string;
        budget_consumed: string;
        hours_tracked: string;
        critical_defects: number;
        open_issues: number;
        resolution_rate_pct: string;
      }>('/api/v1/projects/dashboard', { token: accessToken, companyId: activeCompanyId }),
    enabled,
  });

  const projectsQ = useQuery({
    queryKey: ['projects', 'list', activeCompanyId],
    queryFn: () =>
      apiFetch<Array<{ id: number; project_code: string; name: string; budget_amount: string; billed_amount: string; health_status: string; status: string }>>(
        '/api/v1/projects',
        { token: accessToken, companyId: activeCompanyId }
      ),
    enabled,
  });

  const createProj = useMutation({
    mutationFn: () =>
      apiFetch('/api/v1/projects', {
        method: 'POST',
        token: accessToken,
        companyId: activeCompanyId,
        body: JSON.stringify({ project_code: code, name, budget_amount: budget }),
      }),
    onSuccess: () => {
      setCode('');
      setName('');
      setBudget('');
      qc.invalidateQueries({ queryKey: ['projects'] });
    },
  });

  const d = dashQ.data?.data;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
          Project Management (Executive Dashboard)
        </h1>
        <p className="mt-1 text-sm font-medium text-slate-500">
          Project budgets, milestones, timesheet cost tracking, defect resolution rate, and real-time profitability.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: 'Active Projects', val: d?.active_projects ?? 0, grad: 'from-blue-600 to-indigo-600', icon: FolderKanban },
          { label: 'Budget Consumed', val: d?.budget_consumed ?? '0.0000', grad: 'from-emerald-600 to-teal-500', icon: Wallet },
          { label: 'Hours Tracked', val: d?.hours_tracked ?? '0.00', grad: 'from-violet-600 to-purple-500', icon: Clock },
          { label: 'Critical Defects', val: d?.critical_defects ?? 0, grad: 'from-rose-600 to-amber-500', icon: Bug },
        ].map((card) => {
          const Icon = card.icon;
          return (
            <div key={card.label} className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
              <div className={`h-1.5 bg-gradient-to-r ${card.grad}`} />
              <div className="flex items-center justify-between p-5">
                <div>
                  <div className="text-xs font-bold uppercase tracking-wider text-slate-500">{card.label}</div>
                  <div className="mt-2 font-mono text-2xl font-extrabold tabular-nums">{card.val}</div>
                </div>
                <div className={`flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br ${card.grad} text-white`}>
                  <Icon className="h-5 w-5" />
                </div>
              </div>
            </div>
          );
        })}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          createProj.mutate();
        }}
        className="flex flex-wrap gap-3 rounded-2xl border border-slate-200 bg-slate-50/70 p-4 dark:border-slate-800 dark:bg-slate-900"
      >
        <input required placeholder="Project Code (PRJ-01)" value={code} onChange={(e) => setCode(e.target.value)} className="w-40 rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold dark:border-slate-700 dark:bg-slate-800" />
        <input required placeholder="Project Name" value={name} onChange={(e) => setName(e.target.value)} className="flex-1 rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold dark:border-slate-700 dark:bg-slate-800" />
        <input required type="number" step="0.01" placeholder="Budget Amount" value={budget} onChange={(e) => setBudget(e.target.value)} className="w-44 rounded-xl border border-slate-300 bg-white px-3 py-2 font-mono text-sm font-semibold dark:border-slate-700 dark:bg-slate-800" />
        <button type="submit" className="flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 px-4 py-2 text-sm font-bold text-white">
          <Plus className="h-4 w-4" /> Create Project
        </button>
      </form>

      <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
            <tr>
              <th className="px-5 py-3.5">Code</th>
              <th className="px-5 py-3.5">Project Name</th>
              <th className="px-5 py-3.5 text-right">Budget</th>
              <th className="px-5 py-3.5 text-right">Billed</th>
              <th className="px-5 py-3.5">Health</th>
              <th className="px-5 py-3.5">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
            {(projectsQ.data?.data ?? []).map((p) => (
              <tr key={p.id}>
                <td className="px-5 py-3 font-mono font-bold text-blue-600">{p.project_code}</td>
                <td className="px-5 py-3 font-semibold">{p.name}</td>
                <td className="px-5 py-3 text-right font-mono tabular-nums">{p.budget_amount}</td>
                <td className="px-5 py-3 text-right font-mono tabular-nums">{p.billed_amount}</td>
                <td className="px-5 py-3"><span className="rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-bold text-emerald-700">{p.health_status}</span></td>
                <td className="px-5 py-3 text-xs font-bold">{p.status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
