import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowRight, CheckCircle2, GitBranch, Plus, Trash2 } from 'lucide-react';
import { apiFetch } from '../lib/api';
import { useAuthStore } from '../store/authStore';

interface WorkflowStep {
  step: number;
  role: string;
  department: string;
  sla_hours: number;
  notify: boolean;
}

interface ApprovalPolicyRow {
  id: number;
  module_name: string;
  document_type: string;
  min_amount: string;
  steps_json: WorkflowStep[];
  is_active: boolean;
}

export const WorkflowBuilderPage: React.FC = () => {
  const { accessToken, activeCompanyId } = useAuthStore();
  const qc = useQueryClient();
  const enabled = !!accessToken && !!activeCompanyId;

  const [moduleName, setModuleName] = useState('procurement');
  const [documentType, setDocumentType] = useState('PURCHASE_ORDER');
  const [minAmount, setMinAmount] = useState('25000.00');
  const [steps, setSteps] = useState<WorkflowStep[]>([
    { step: 1, role: 'DEPARTMENT_MANAGER', department: 'Operations', sla_hours: 24, notify: true },
    { step: 2, role: 'FINANCE_CONTROLLER', department: 'Finance', sla_hours: 48, notify: true },
  ]);
  const [notice, setNotice] = useState<string | null>(null);

  const policiesQ = useQuery({
    queryKey: ['approval-policies', activeCompanyId],
    queryFn: () =>
      apiFetch<ApprovalPolicyRow[]>('/api/v1/admin/approval-policies', {
        token: accessToken,
        companyId: activeCompanyId,
      }),
    enabled,
  });

  const createPolicy = useMutation({
    mutationFn: () =>
      apiFetch('/api/v1/admin/approval-policies', {
        method: 'POST',
        token: accessToken,
        companyId: activeCompanyId,
        body: JSON.stringify({
          module_name: moduleName,
          document_type: documentType.trim().toUpperCase(),
          min_amount: minAmount,
          steps_json: steps,
        }),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['approval-policies'] });
      setNotice(`Activated workflow policy for ${documentType.toUpperCase()} (≥ ${minAmount}).`);
    },
    onError: (err: unknown) => {
      setNotice(err instanceof Error ? err.message : 'Failed to save workflow policy.');
    },
  });

  const addStage = () => {
    setSteps((prev) => [
      ...prev,
      { step: prev.length + 1, role: 'DIRECTOR', department: 'Executive', sla_hours: 24, notify: true },
    ]);
  };

  const removeStage = (idx: number) => {
    setSteps((prev) => prev.filter((_, i) => i !== idx).map((s, i) => ({ ...s, step: i + 1 })));
  };

  const updateStage = (idx: number, patch: Partial<WorkflowStep>) => {
    setSteps((prev) => prev.map((s, i) => (i === idx ? { ...s, ...patch } : s)));
  };

  return (
    <div className="space-y-6">
      <div>
        <span className="inline-flex items-center gap-1.5 rounded-full bg-purple-50 px-3 py-1 text-xs font-bold text-purple-700 dark:bg-purple-950/60 dark:text-purple-300">
          <GitBranch className="h-3.5 w-3.5" /> Visual No-Code Approval Engine
        </span>
        <h1 className="mt-2 font-display text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
          Visual Workflow Builder
        </h1>
        <p className="mt-1 text-sm font-medium text-slate-500">
          Configure multi-stage approval pipelines with amount thresholds, department routing, role gates, and SLA escalations.
        </p>
      </div>

      {notice && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-semibold text-emerald-800">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      {/* Interactive Visual Builder Canvas */}
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <label className="mb-1 block text-xs font-bold uppercase text-slate-500">Module</label>
            <select
              value={moduleName}
              onChange={(e) => setModuleName(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3 py-2.5 text-sm font-semibold dark:border-slate-700 dark:bg-slate-950"
            >
              <option value="procurement">Procurement & Purchase</option>
              <option value="sales">Sales Management</option>
              <option value="finance">Finance & Accounting</option>
              <option value="hr_payroll">HR & Payroll</option>
              <option value="inventory">Inventory & Warehouse</option>
              <option value="manufacturing">Manufacturing</option>
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-bold uppercase text-slate-500">Document Type</label>
            <input
              value={documentType}
              onChange={(e) => setDocumentType(e.target.value)}
              placeholder="e.g. PURCHASE_ORDER"
              className="w-full rounded-xl border border-slate-300 px-3 py-2.5 text-sm font-semibold dark:border-slate-700 dark:bg-slate-950"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-bold uppercase text-slate-500">Amount Threshold (≥)</label>
            <input
              value={minAmount}
              onChange={(e) => setMinAmount(e.target.value)}
              placeholder="25000.00"
              className="w-full rounded-xl border border-slate-300 px-3 py-2.5 font-mono text-sm font-semibold dark:border-slate-700 dark:bg-slate-950"
            />
          </div>
        </div>

        {/* Visual Flow Pipeline */}
        <div className="mt-6">
          <div className="mb-3 flex items-center justify-between">
            <div className="text-xs font-extrabold uppercase tracking-wider text-slate-500">
              Approval Stage Pipeline ({steps.length} stages)
            </div>
            <button
              type="button"
              onClick={addStage}
              className="inline-flex items-center gap-1 rounded-xl border border-blue-200 bg-blue-50 px-3 py-1.5 text-xs font-bold text-blue-700 hover:bg-blue-100"
            >
              <Plus className="h-3.5 w-3.5" /> Add Stage
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            {steps.map((st, idx) => (
              <React.Fragment key={st.step}>
                <div className="w-64 rounded-2xl border border-slate-200 bg-slate-50/80 p-4 dark:border-slate-700 dark:bg-slate-950">
                  <div className="flex items-center justify-between">
                    <span className="rounded-full bg-blue-600 px-2.5 py-0.5 text-[10px] font-extrabold text-white">
                      Stage {st.step}
                    </span>
                    {steps.length > 1 && (
                      <button
                        type="button"
                        onClick={() => removeStage(idx)}
                        className="text-slate-400 hover:text-rose-600"
                        title="Remove stage"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    )}
                  </div>
                  <div className="mt-3 space-y-2">
                    <input
                      value={st.role}
                      onChange={(e) => updateStage(idx, { role: e.target.value })}
                      placeholder="Approver Role"
                      className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-bold dark:border-slate-700 dark:bg-slate-900"
                    />
                    <input
                      value={st.department}
                      onChange={(e) => updateStage(idx, { department: e.target.value })}
                      placeholder="Department"
                      className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-medium dark:border-slate-700 dark:bg-slate-900"
                    />
                    <div className="flex items-center justify-between text-[11px] font-semibold text-slate-500">
                      <span>Escalation SLA (hrs):</span>
                      <input
                        type="number"
                        min={1}
                        value={st.sla_hours}
                        onChange={(e) => updateStage(idx, { sla_hours: Number(e.target.value) || 24 })}
                        className="w-16 rounded border border-slate-300 bg-white px-2 py-0.5 text-right font-mono text-xs dark:border-slate-700 dark:bg-slate-900"
                      />
                    </div>
                  </div>
                </div>
                {idx < steps.length - 1 && <ArrowRight className="h-5 w-5 text-blue-500" />}
              </React.Fragment>
            ))}
          </div>
        </div>

        <div className="mt-6 flex justify-end">
          <button
            type="button"
            disabled={createPolicy.isPending}
            onClick={() => createPolicy.mutate()}
            className="rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 px-5 py-2.5 text-sm font-bold text-white shadow-sm hover:opacity-95 disabled:opacity-50"
          >
            {createPolicy.isPending ? 'Saving Workflow...' : 'Publish & Activate Workflow'}
          </button>
        </div>
      </div>

      {/* Active Policies Table */}
      <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
        <div className="border-b border-slate-200 px-5 py-4 font-display text-base font-extrabold text-slate-900 dark:border-slate-800 dark:text-white">
          Published Approval Policies ({policiesQ.data?.data?.length ?? 0})
        </div>
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
            <tr>
              <th className="px-5 py-3">Module</th>
              <th className="px-5 py-3">Document Type</th>
              <th className="px-5 py-3 text-right">Threshold</th>
              <th className="px-5 py-3">Stages</th>
              <th className="px-5 py-3">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
            {(policiesQ.data?.data ?? []).length === 0 ? (
              <tr>
                <td colSpan={5} className="px-5 py-6 text-center text-sm text-slate-500">
                  No approval policies published yet. Use the visual builder above to create your first workflow.
                </td>
              </tr>
            ) : (
              (policiesQ.data?.data ?? []).map((p) => (
                <tr key={p.id}>
                  <td className="px-5 py-3 font-bold uppercase text-blue-600">{p.module_name}</td>
                  <td className="px-5 py-3 font-bold text-slate-900 dark:text-white">{p.document_type}</td>
                  <td className="px-5 py-3 text-right font-mono tabular-nums">{p.min_amount}</td>
                  <td className="px-5 py-3 text-xs font-semibold text-slate-600 dark:text-slate-300">
                    {Array.isArray(p.steps_json)
                      ? p.steps_json.map((s) => s.role || `Step ${s.step}`).join(' → ')
                      : '1 Stage'}
                  </td>
                  <td className="px-5 py-3">
                    <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-bold text-emerald-700">
                      {p.is_active ? 'Active' : 'Inactive'}
                    </span>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};
