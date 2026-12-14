import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { CheckCircle2, Layers } from 'lucide-react';
import { apiFetch } from '../lib/api';
import { useAuthStore } from '../store/authStore';

interface IndustryTemplate {
  code: string;
  name: string;
  description: string;
  priority_modules: string[];
  terminology: Record<string, string>;
  default_workflows: string[];
}

export const IndustryTemplatesPage: React.FC = () => {
  const { accessToken, activeCompanyId } = useAuthStore();
  const qc = useQueryClient();
  const enabled = !!accessToken && !!activeCompanyId;
  const [notice, setNotice] = useState<string | null>(null);

  const tplQ = useQuery({
    queryKey: ['industry-templates', activeCompanyId],
    queryFn: () =>
      apiFetch<{ active_template: string | null; templates: IndustryTemplate[] }>('/api/v1/admin/industry-templates', {
        token: accessToken,
        companyId: activeCompanyId,
      }),
    enabled,
  });

  const applyTpl = useMutation({
    mutationFn: (template_code: string) =>
      apiFetch('/api/v1/admin/industry-template', {
        method: 'POST',
        token: accessToken,
        companyId: activeCompanyId,
        body: JSON.stringify({ template_code }),
      }),
    onSuccess: (_, code) => {
      qc.invalidateQueries({ queryKey: ['industry-templates'] });
      setNotice(`Applied ${code} industry template to active company in MySQL.`);
    },
  });

  const activeCode = tplQ.data?.data?.active_template;
  const templates = tplQ.data?.data?.templates ?? [];

  return (
    <div className="space-y-6">
      <div>
        <span className="inline-flex items-center gap-1.5 rounded-full bg-teal-50 px-3 py-1 text-xs font-bold text-teal-700 dark:bg-teal-950/60 dark:text-teal-300">
          <Layers className="h-3.5 w-3.5" /> 11 Configurable Industry Blueprints
        </span>
        <h1 className="mt-2 font-display text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
          Industry Configuration Templates
        </h1>
        <p className="mt-1 text-sm font-medium text-slate-500">
          Tailor module focus, business terminology, and default workflows for your industry on one unified ERP platform.
        </p>
      </div>

      {notice && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-semibold text-emerald-800">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      <div className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-3">
        {templates.map((tpl) => {
          const isActive = activeCode === tpl.code;
          return (
            <div
              key={tpl.code}
              className={`flex flex-col justify-between rounded-2xl border p-5 shadow-xs transition-all ${
                isActive
                  ? 'border-blue-500 bg-blue-50/40 ring-2 ring-blue-500/20 dark:bg-blue-950/20'
                  : 'border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900'
              }`}
            >
              <div>
                <div className="flex items-center justify-between">
                  <h2 className="font-display text-lg font-extrabold text-slate-900 dark:text-white">{tpl.name}</h2>
                  {isActive && (
                    <span className="rounded-full bg-blue-600 px-2.5 py-0.5 text-[10px] font-extrabold text-white">
                      Active
                    </span>
                  )}
                </div>
                <p className="mt-1.5 text-xs font-medium leading-relaxed text-slate-600 dark:text-slate-400">
                  {tpl.description}
                </p>

                <div className="mt-4">
                  <div className="text-[10px] font-extrabold uppercase tracking-wider text-slate-400">
                    Priority Modules
                  </div>
                  <div className="mt-1.5 flex flex-wrap gap-1.5">
                    {tpl.priority_modules.map((m) => (
                      <span
                        key={m}
                        className="rounded-lg bg-slate-100 px-2 py-0.5 text-[11px] font-bold text-slate-700 dark:bg-slate-800 dark:text-slate-300"
                      >
                        {m}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="mt-3">
                  <div className="text-[10px] font-extrabold uppercase tracking-wider text-slate-400">
                    Default Workflows
                  </div>
                  <ul className="mt-1 space-y-0.5 text-xs font-medium text-slate-600 dark:text-slate-400">
                    {tpl.default_workflows.map((w) => (
                      <li key={w}>• {w}</li>
                    ))}
                  </ul>
                </div>
              </div>

              <button
                onClick={() => applyTpl.mutate(tpl.code)}
                disabled={applyTpl.isPending || isActive}
                className={`mt-5 w-full rounded-xl py-2.5 text-xs font-bold transition-all ${
                  isActive
                    ? 'bg-emerald-600 text-white'
                    : 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white hover:opacity-95 disabled:opacity-50'
                }`}
              >
                {isActive ? 'Currently Active Template' : 'Apply Industry Template'}
              </button>
            </div>
          );
        })}
      </div>
    </div>
  );
};
