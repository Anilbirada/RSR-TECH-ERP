import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { AlertTriangle, CheckCircle2, Clock, ListChecks, ShieldAlert, XCircle } from 'lucide-react';
import { apiFetch } from '../lib/api';
import { useAuthStore } from '../store/authStore';

interface WorkCentrePayload {
  summary: {
    pending_approvals: number;
    open_tasks: number;
    open_exceptions: number;
    pending_leaves: number;
    completed_items: number;
  };
  approvals: Array<{ id: number; document_type: string; document_id: number; status: string; remarks: string | null }>;
  tasks: Array<{ id: number; project_id: number; title: string; status: string; due_date: string | null }>;
  exceptions: Array<{ id: number; severity: string; category: string; title: string; status: string }>;
  pending_leaves: Array<{ id: number; employee_id: number; start_date: string; end_date: string; days: string; status: string }>;
  recent_activity: Array<{ id: number; module_name: string; entity_type: string; action: string; created_at: string }>;
}

export const WorkCentrePage: React.FC = () => {
  const [tab, setTab] = useState<'approvals' | 'tasks' | 'exceptions' | 'activity'>('approvals');
  const { accessToken, activeCompanyId } = useAuthStore();
  const qc = useQueryClient();
  const enabled = !!accessToken && !!activeCompanyId;

  const wcQ = useQuery({
    queryKey: ['work-centre', activeCompanyId],
    queryFn: () =>
      apiFetch<WorkCentrePayload>('/api/v1/admin/work-centre', {
        token: accessToken,
        companyId: activeCompanyId,
      }),
    enabled,
  });

  const decideApproval = useMutation({
    mutationFn: ({ id, decision }: { id: number; decision: 'APPROVED' | 'REJECTED' }) =>
      apiFetch(`/api/v1/admin/approval-requests/${id}/decide`, {
        method: 'POST',
        token: accessToken,
        companyId: activeCompanyId,
        body: JSON.stringify({ decision, remarks: `Decided via Unified Work Centre (${decision})` }),
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['work-centre'] }),
  });

  const resolveException = useMutation({
    mutationFn: (id: number) =>
      apiFetch(`/api/v1/manufacturing/exceptions/${id}/resolve`, {
        method: 'POST',
        token: accessToken,
        companyId: activeCompanyId,
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['work-centre'] }),
  });

  const data = wcQ.data?.data;
  const s = data?.summary;

  return (
    <div className="space-y-6">
      <div>
        <span className="inline-flex items-center rounded-full bg-indigo-50 px-3 py-1 text-xs font-bold text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300">
          Centralised Work & Approval Inbox
        </span>
        <h1 className="mt-2 font-display text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
          Unified Work & Approval Centre
        </h1>
        <p className="mt-1 text-sm font-medium text-slate-500">
          My approvals, project tasks, operational escalations, HR leave requests, and full audit activity in one place.
        </p>
      </div>

      {/* KPI Summary Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: 'Pending Approvals', val: s?.pending_approvals ?? 0, grad: 'from-blue-600 to-indigo-600', icon: Clock },
          { label: 'Open Tasks', val: s?.open_tasks ?? 0, grad: 'from-violet-600 to-purple-600', icon: ListChecks },
          { label: 'Escalations & Alerts', val: s?.open_exceptions ?? 0, grad: 'from-amber-500 to-rose-500', icon: ShieldAlert },
          { label: 'Completed Items', val: s?.completed_items ?? 0, grad: 'from-emerald-600 to-teal-500', icon: CheckCircle2 },
        ].map((card) => {
          const Icon = card.icon;
          return (
            <div key={card.label} className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
              <div className={`h-1.5 bg-gradient-to-r ${card.grad}`} />
              <div className="flex items-center justify-between p-5">
                <div>
                  <div className="text-xs font-bold uppercase tracking-wider text-slate-500">{card.label}</div>
                  <div className="mt-2 font-mono text-2xl font-extrabold tabular-nums text-slate-900 dark:text-white">{card.val}</div>
                </div>
                <div className={`flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br ${card.grad} text-white`}>
                  <Icon className="h-5 w-5" />
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-slate-200 dark:border-slate-800">
        {(
          [
            ['approvals', `My Approvals (${data?.approvals.length ?? 0})`],
            ['tasks', `My Tasks (${data?.tasks.length ?? 0})`],
            ['exceptions', `Exceptions & Leaves (${(data?.exceptions.length ?? 0) + (data?.pending_leaves.length ?? 0)})`],
            ['activity', `Audit Activity (${data?.recent_activity.length ?? 0})`],
          ] as const
        ).map(([k, label]) => (
          <button
            key={k}
            onClick={() => setTab(k)}
            className={`border-b-2 px-4 py-3 text-sm font-bold ${
              tab === k ? 'border-blue-600 text-blue-600' : 'border-transparent text-slate-500'
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {tab === 'approvals' && (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
              <tr>
                <th className="px-5 py-3.5">Document Type</th>
                <th className="px-5 py-3.5">Ref ID</th>
                <th className="px-5 py-3.5">Remarks</th>
                <th className="px-5 py-3.5">Status</th>
                <th className="px-5 py-3.5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(data?.approvals ?? []).length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-5 py-8 text-center text-sm text-slate-500">
                    No approval requests waiting in your queue.
                  </td>
                </tr>
              ) : (
                (data?.approvals ?? []).map((row) => (
                  <tr key={row.id}>
                    <td className="px-5 py-3.5 font-bold text-slate-900 dark:text-white">{row.document_type}</td>
                    <td className="px-5 py-3.5 font-mono text-xs text-slate-500">#{row.document_id}</td>
                    <td className="px-5 py-3.5 text-slate-600 dark:text-slate-300">{row.remarks || '—'}</td>
                    <td className="px-5 py-3.5">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${
                          row.status === 'APPROVED'
                            ? 'bg-emerald-50 text-emerald-700'
                            : row.status === 'REJECTED'
                            ? 'bg-rose-50 text-rose-700'
                            : 'bg-amber-50 text-amber-700'
                        }`}
                      >
                        {row.status}
                      </span>
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      {row.status === 'PENDING' && (
                        <div className="inline-flex gap-2">
                          <button
                            onClick={() => decideApproval.mutate({ id: row.id, decision: 'APPROVED' })}
                            className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-bold text-white hover:bg-emerald-700"
                          >
                            <CheckCircle2 className="h-3.5 w-3.5" /> Approve
                          </button>
                          <button
                            onClick={() => decideApproval.mutate({ id: row.id, decision: 'REJECTED' })}
                            className="inline-flex items-center gap-1 rounded-lg bg-rose-600 px-3 py-1.5 text-xs font-bold text-white hover:bg-rose-700"
                          >
                            <XCircle className="h-3.5 w-3.5" /> Reject
                          </button>
                        </div>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'tasks' && (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
              <tr>
                <th className="px-5 py-3.5">Task</th>
                <th className="px-5 py-3.5">Project</th>
                <th className="px-5 py-3.5">Due Date</th>
                <th className="px-5 py-3.5">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(data?.tasks ?? []).length === 0 ? (
                <tr>
                  <td colSpan={4} className="px-5 py-8 text-center text-sm text-slate-500">
                    No project tasks assigned yet.
                  </td>
                </tr>
              ) : (
                (data?.tasks ?? []).map((t) => (
                  <tr key={t.id}>
                    <td className="px-5 py-3.5 font-bold text-slate-900 dark:text-white">{t.title}</td>
                    <td className="px-5 py-3.5 font-mono text-xs text-slate-500">PRJ-{t.project_id}</td>
                    <td className="px-5 py-3.5 text-xs font-semibold text-slate-600">{t.due_date || 'Unscheduled'}</td>
                    <td className="px-5 py-3.5">
                      <span className="rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-bold text-blue-700">{t.status}</span>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'exceptions' && (
        <div className="space-y-4">
          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
            <div className="border-b border-slate-200 px-5 py-3.5 font-display text-sm font-extrabold text-slate-900 dark:border-slate-800 dark:text-white">
              Manufacturing & Operational Exceptions
            </div>
            <div className="divide-y divide-slate-100 dark:divide-slate-800">
              {(data?.exceptions ?? []).length === 0 ? (
                <div className="px-5 py-6 text-center text-sm text-slate-500">No open operational exceptions.</div>
              ) : (
                (data?.exceptions ?? []).map((ex) => (
                  <div key={ex.id} className="flex items-center justify-between px-5 py-3.5">
                    <div className="flex items-center gap-3">
                      <AlertTriangle className="h-4 w-4 text-amber-600" />
                      <div>
                        <div className="text-sm font-bold text-slate-900 dark:text-white">{ex.title}</div>
                        <div className="text-xs text-slate-500">
                          {ex.category} · Severity: {ex.severity}
                        </div>
                      </div>
                    </div>
                    <button
                      onClick={() => resolveException.mutate(ex.id)}
                      className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-bold text-white hover:bg-emerald-700"
                    >
                      Mark Resolved
                    </button>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {tab === 'activity' && (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
              <tr>
                <th className="px-5 py-3.5">Time (UTC)</th>
                <th className="px-5 py-3.5">Module</th>
                <th className="px-5 py-3.5">Entity</th>
                <th className="px-5 py-3.5">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(data?.recent_activity ?? []).map((lg) => (
                <tr key={lg.id}>
                  <td className="px-5 py-3 font-mono text-xs text-slate-500">{lg.created_at}</td>
                  <td className="px-5 py-3 font-bold uppercase text-blue-600">{lg.module_name}</td>
                  <td className="px-5 py-3 font-semibold text-slate-700 dark:text-slate-300">{lg.entity_type}</td>
                  <td className="px-5 py-3 font-mono text-xs font-bold">{lg.action}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
