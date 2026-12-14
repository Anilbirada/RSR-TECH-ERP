import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Building2, Calendar, GitBranch, Layers, Plus } from 'lucide-react';
import { apiFetch } from '../lib/api';
import { useAuthStore } from '../store/authStore';

export const OrganisationPage: React.FC = () => {
  const [tab, setTab] = useState<'companies' | 'branches' | 'departments' | 'fiscal'>('companies');
  const [branchCode, setBranchCode] = useState('');
  const [branchName, setBranchName] = useState('');
  const [deptCode, setDeptCode] = useState('');
  const [deptName, setDeptName] = useState('');
  const { accessToken, activeCompanyId } = useAuthStore();
  const qc = useQueryClient();

  const companiesQ = useQuery({
    queryKey: ['org', 'companies'],
    queryFn: () => apiFetch<Array<{ id: number; code: string; legal_name: string; base_currency: string; timezone: string; inventory_valuation: string }>>('/api/v1/org/companies', { token: accessToken }),
    enabled: !!accessToken,
  });

  const branchesQ = useQuery({
    queryKey: ['org', 'branches', activeCompanyId],
    queryFn: () => apiFetch<Array<{ id: number; code: string; name: string; is_headquarters: boolean }>>('/api/v1/org/branches', { token: accessToken, companyId: activeCompanyId }),
    enabled: !!accessToken && !!activeCompanyId,
  });

  const deptsQ = useQuery({
    queryKey: ['org', 'departments', activeCompanyId],
    queryFn: () => apiFetch<Array<{ id: number; code: string; name: string }>>('/api/v1/org/departments', { token: accessToken, companyId: activeCompanyId }),
    enabled: !!accessToken && !!activeCompanyId,
  });

  const fiscalQ = useQuery({
    queryKey: ['org', 'fiscal', activeCompanyId],
    queryFn: () =>
      apiFetch<Array<{ id: number; name: string; start_date: string; end_date: string; status: string; periods: Array<{ id: number; period_name: string; status: string }> }>>(
        '/api/v1/org/fiscal-years',
        { token: accessToken, companyId: activeCompanyId }
      ),
    enabled: !!accessToken && !!activeCompanyId,
  });

  const createBranch = useMutation({
    mutationFn: () =>
      apiFetch('/api/v1/org/branches', {
        method: 'POST',
        token: accessToken,
        companyId: activeCompanyId,
        body: JSON.stringify({ code: branchCode, name: branchName }),
      }),
    onSuccess: () => {
      setBranchCode('');
      setBranchName('');
      qc.invalidateQueries({ queryKey: ['org', 'branches', activeCompanyId] });
    },
  });

  const createDept = useMutation({
    mutationFn: () =>
      apiFetch('/api/v1/org/departments', {
        method: 'POST',
        token: accessToken,
        companyId: activeCompanyId,
        body: JSON.stringify({ code: deptCode, name: deptName }),
      }),
    onSuccess: () => {
      setDeptCode('');
      setDeptName('');
      qc.invalidateQueries({ queryKey: ['org', 'departments', activeCompanyId] });
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
            Organisation Management
          </h1>
          <p className="mt-1 text-sm font-medium text-slate-500">
            Multi-company hierarchy, branches, departments, and fiscal periods backed by MySQL 8.4 LTS.
          </p>
        </div>
      </div>

      {/* Live KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: 'Authorised Companies', val: companiesQ.data?.data.length ?? 0, grad: 'from-blue-600 to-indigo-600', icon: Building2 },
          { label: 'Active Company Branches', val: branchesQ.data?.data.length ?? 0, grad: 'from-emerald-600 to-teal-500', icon: GitBranch },
          { label: 'Active Company Departments', val: deptsQ.data?.data.length ?? 0, grad: 'from-violet-600 to-purple-500', icon: Layers },
          { label: 'Fiscal Years Configured', val: fiscalQ.data?.data.length ?? 0, grad: 'from-amber-500 to-orange-500', icon: Calendar },
        ].map((card) => {
          const Icon = card.icon;
          return (
            <div key={card.label} className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
              <div className={`h-1.5 bg-gradient-to-r ${card.grad}`} />
              <div className="flex items-center justify-between p-5">
                <div>
                  <div className="text-xs font-bold uppercase tracking-wider text-slate-500">{card.label}</div>
                  <div className="mt-2 font-display text-3xl font-extrabold tabular-nums text-slate-900 dark:text-white">
                    {card.val}
                  </div>
                </div>
                <div className={`flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br ${card.grad} text-white`}>
                  <Icon className="h-5 w-5" />
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Section Tabs */}
      <div className="flex gap-2 border-b border-slate-200 dark:border-slate-800">
        {(
          [
            ['companies', 'Companies'],
            ['branches', 'Branches'],
            ['departments', 'Departments'],
            ['fiscal', 'Fiscal Years & Periods'],
          ] as const
        ).map(([key, label]) => (
          <button
            key={key}
            onClick={() => setTab(key)}
            className={`border-b-2 px-4 py-3 text-sm font-bold transition ${
              tab === key
                ? 'border-blue-600 text-blue-600'
                : 'border-transparent text-slate-500 hover:text-slate-800 dark:hover:text-slate-200'
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {tab === 'companies' && (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
              <tr>
                <th className="px-5 py-3.5">Code</th>
                <th className="px-5 py-3.5">Legal Name</th>
                <th className="px-5 py-3.5">Currency</th>
                <th className="px-5 py-3.5">Timezone</th>
                <th className="px-5 py-3.5">Valuation</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(companiesQ.data?.data ?? []).map((c) => (
                <tr key={c.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                  <td className="px-5 py-3.5 font-mono font-bold text-blue-600">{c.code}</td>
                  <td className="px-5 py-3.5 font-semibold">{c.legal_name}</td>
                  <td className="px-5 py-3.5 font-mono font-semibold">{c.base_currency}</td>
                  <td className="px-5 py-3.5 text-slate-600 dark:text-slate-300">{c.timezone}</td>
                  <td className="px-5 py-3.5">
                    <span className="rounded-full bg-indigo-50 px-2.5 py-1 text-xs font-bold text-indigo-700">
                      {c.inventory_valuation}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'branches' && (
        <div className="space-y-4">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              createBranch.mutate();
            }}
            className="flex flex-wrap gap-3 rounded-2xl border border-slate-200 bg-slate-50/60 p-4 dark:border-slate-800 dark:bg-slate-900"
          >
            <input
              required
              placeholder="Branch Code (e.g. TX-PLANT)"
              value={branchCode}
              onChange={(e) => setBranchCode(e.target.value)}
              className="rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-sm font-semibold dark:border-slate-700 dark:bg-slate-800"
            />
            <input
              required
              placeholder="Branch Name"
              value={branchName}
              onChange={(e) => setBranchName(e.target.value)}
              className="flex-1 rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-sm font-semibold dark:border-slate-700 dark:bg-slate-800"
            />
            <button
              type="submit"
              className="flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 px-4 py-2 text-sm font-bold text-white"
            >
              <Plus className="h-4 w-4" /> Add Branch
            </button>
          </form>
          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
                <tr>
                  <th className="px-5 py-3.5">Code</th>
                  <th className="px-5 py-3.5">Branch Name</th>
                  <th className="px-5 py-3.5">HQ</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {(branchesQ.data?.data ?? []).map((b) => (
                  <tr key={b.id}>
                    <td className="px-5 py-3.5 font-mono font-bold text-emerald-600">{b.code}</td>
                    <td className="px-5 py-3.5 font-semibold">{b.name}</td>
                    <td className="px-5 py-3.5">{b.is_headquarters ? 'Headquarters' : 'Branch'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'departments' && (
        <div className="space-y-4">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              createDept.mutate();
            }}
            className="flex flex-wrap gap-3 rounded-2xl border border-slate-200 bg-slate-50/60 p-4 dark:border-slate-800 dark:bg-slate-900"
          >
            <input
              required
              placeholder="Dept Code (e.g. ENG)"
              value={deptCode}
              onChange={(e) => setDeptCode(e.target.value)}
              className="rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-sm font-semibold dark:border-slate-700 dark:bg-slate-800"
            />
            <input
              required
              placeholder="Department Name"
              value={deptName}
              onChange={(e) => setDeptName(e.target.value)}
              className="flex-1 rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-sm font-semibold dark:border-slate-700 dark:bg-slate-800"
            />
            <button
              type="submit"
              className="flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-violet-600 to-indigo-600 px-4 py-2 text-sm font-bold text-white"
            >
              <Plus className="h-4 w-4" /> Add Department
            </button>
          </form>
          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
                <tr>
                  <th className="px-5 py-3.5">Code</th>
                  <th className="px-5 py-3.5">Department Name</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {(deptsQ.data?.data ?? []).map((d) => (
                  <tr key={d.id}>
                    <td className="px-5 py-3.5 font-mono font-bold text-violet-600">{d.code}</td>
                    <td className="px-5 py-3.5 font-semibold">{d.name}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'fiscal' && (
        <div className="space-y-4">
          {(fiscalQ.data?.data ?? []).map((fy) => (
            <div key={fy.id} className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-center justify-between">
                <div className="font-display text-lg font-extrabold">{fy.name}</div>
                <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-bold text-emerald-700">{fy.status}</span>
              </div>
              <div className="mt-1 text-xs font-semibold text-slate-500">
                {fy.start_date} to {fy.end_date}
              </div>
              <div className="mt-4 flex flex-wrap gap-2">
                {fy.periods.map((p) => (
                  <span key={p.id} className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-bold">
                    {p.period_name} — {p.status}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
