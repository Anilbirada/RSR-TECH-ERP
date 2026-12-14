import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowRightCircle, Briefcase, LifeBuoy, Plus, TrendingUp, Users } from 'lucide-react';
import { apiFetch } from '../lib/api';
import { useAuthStore } from '../store/authStore';

export const CrmPage: React.FC = () => {
  const [tab, setTab] = useState<'leads' | 'customers' | 'opportunities' | 'tickets'>('leads');
  const [leadName, setLeadName] = useState('');
  const [leadComp, setLeadComp] = useState('');
  const [leadEmail, setLeadEmail] = useState('');
  const { accessToken, activeCompanyId } = useAuthStore();
  const qc = useQueryClient();
  const enabled = !!accessToken && !!activeCompanyId;

  const dashQ = useQuery({
    queryKey: ['crm', 'dashboard', activeCompanyId],
    queryFn: () =>
      apiFetch<{ open_leads: number; total_customers: number; pipeline_value: string; weighted_forecast: string; open_tickets: number }>(
        '/api/v1/crm/dashboard',
        { token: accessToken, companyId: activeCompanyId }
      ),
    enabled,
  });

  const leadsQ = useQuery({
    queryKey: ['crm', 'leads', activeCompanyId],
    queryFn: () =>
      apiFetch<Array<{ id: number; lead_code: string; full_name: string; company_name?: string; email?: string; score: number; status: string }>>(
        '/api/v1/crm/leads',
        { token: accessToken, companyId: activeCompanyId }
      ),
    enabled,
  });

  const custsQ = useQuery({
    queryKey: ['crm', 'customers', activeCompanyId],
    queryFn: () =>
      apiFetch<Array<{ id: number; customer_code: string; name: string; customer_type: string; credit_limit: string; payment_terms: number }>>(
        '/api/v1/crm/customers',
        { token: accessToken, companyId: activeCompanyId }
      ),
    enabled,
  });

  const oppsQ = useQuery({
    queryKey: ['crm', 'opportunities', activeCompanyId],
    queryFn: () =>
      apiFetch<Array<{ id: number; title: string; stage: string; expected_value: string; probability_pct: string; status: string }>>(
        '/api/v1/crm/opportunities',
        { token: accessToken, companyId: activeCompanyId }
      ),
    enabled,
  });

  const ticketsQ = useQuery({
    queryKey: ['crm', 'tickets', activeCompanyId],
    queryFn: () =>
      apiFetch<Array<{ id: number; ticket_number: string; subject: string; priority: string; status: string }>>(
        '/api/v1/crm/tickets',
        { token: accessToken, companyId: activeCompanyId }
      ),
    enabled,
  });

  const createLead = useMutation({
    mutationFn: () =>
      apiFetch('/api/v1/crm/leads', {
        method: 'POST',
        token: accessToken,
        companyId: activeCompanyId,
        body: JSON.stringify({ full_name: leadName, company_name: leadComp || undefined, email: leadEmail || undefined }),
      }),
    onSuccess: () => {
      setLeadName('');
      setLeadComp('');
      setLeadEmail('');
      qc.invalidateQueries({ queryKey: ['crm'] });
    },
  });

  const convertLead = useMutation({
    mutationFn: (id: number) =>
      apiFetch(`/api/v1/crm/leads/${id}/convert`, {
        method: 'POST',
        token: accessToken,
        companyId: activeCompanyId,
        body: JSON.stringify({ credit_limit: '50000.0000' }),
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['crm'] }),
  });

  const d = dashQ.data?.data;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
          Complete CRM
        </h1>
        <p className="mt-1 text-sm font-medium text-slate-500">
          Lead capture & conversion, customer accounts with credit limits, sales pipeline, and SLA support tickets.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: 'Open Leads', val: d?.open_leads ?? 0, grad: 'from-blue-600 to-indigo-600', icon: Users },
          { label: 'Pipeline Value', val: d?.pipeline_value ?? '0.0000', grad: 'from-emerald-600 to-teal-500', icon: TrendingUp },
          { label: 'Weighted Forecast', val: d?.weighted_forecast ?? '0.0000', grad: 'from-violet-600 to-purple-500', icon: Briefcase },
          { label: 'Open Support Tickets', val: d?.open_tickets ?? 0, grad: 'from-amber-500 to-rose-500', icon: LifeBuoy },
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

      <div className="flex gap-2 border-b border-slate-200 dark:border-slate-800">
        {(
          [
            ['leads', 'Leads'],
            ['customers', 'Customers'],
            ['opportunities', 'Opportunities'],
            ['tickets', 'Support Tickets'],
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

      {tab === 'leads' && (
        <div className="space-y-4">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              createLead.mutate();
            }}
            className="flex flex-wrap gap-3 rounded-2xl border border-slate-200 bg-slate-50/70 p-4 dark:border-slate-800 dark:bg-slate-900"
          >
            <input required placeholder="Contact Full Name" value={leadName} onChange={(e) => setLeadName(e.target.value)} className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold dark:border-slate-700 dark:bg-slate-800" />
            <input placeholder="Company Name" value={leadComp} onChange={(e) => setLeadComp(e.target.value)} className="flex-1 rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold dark:border-slate-700 dark:bg-slate-800" />
            <input placeholder="Email" value={leadEmail} onChange={(e) => setLeadEmail(e.target.value)} className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold dark:border-slate-700 dark:bg-slate-800" />
            <button type="submit" className="flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 px-4 py-2 text-sm font-bold text-white">
              <Plus className="h-4 w-4" /> Capture Lead
            </button>
          </form>

          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
                <tr>
                  <th className="px-5 py-3.5">Code</th>
                  <th className="px-5 py-3.5">Contact</th>
                  <th className="px-5 py-3.5">Company</th>
                  <th className="px-5 py-3.5">Status</th>
                  <th className="px-5 py-3.5">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {(leadsQ.data?.data ?? []).map((l) => (
                  <tr key={l.id}>
                    <td className="px-5 py-3 font-mono font-bold text-blue-600">{l.lead_code}</td>
                    <td className="px-5 py-3 font-semibold">{l.full_name}</td>
                    <td className="px-5 py-3 text-slate-600 dark:text-slate-300">{l.company_name || '-'}</td>
                    <td className="px-5 py-3"><span className="rounded-full bg-indigo-50 px-2.5 py-1 text-xs font-bold text-indigo-700">{l.status}</span></td>
                    <td className="px-5 py-3">
                      {l.status !== 'CONVERTED' && (
                        <button onClick={() => convertLead.mutate(l.id)} className="inline-flex items-center gap-1 rounded-lg bg-emerald-50 px-2.5 py-1 text-xs font-bold text-emerald-700">
                          <ArrowRightCircle className="h-3.5 w-3.5" /> Convert to Customer
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'customers' && (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
              <tr>
                <th className="px-5 py-3.5">Code</th>
                <th className="px-5 py-3.5">Customer Name</th>
                <th className="px-5 py-3.5">Type</th>
                <th className="px-5 py-3.5 text-right">Credit Limit</th>
                <th className="px-5 py-3.5">Terms</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(custsQ.data?.data ?? []).map((c) => (
                <tr key={c.id}>
                  <td className="px-5 py-3 font-mono font-bold text-blue-600">{c.customer_code}</td>
                  <td className="px-5 py-3 font-semibold">{c.name}</td>
                  <td className="px-5 py-3 text-xs font-bold">{c.customer_type}</td>
                  <td className="px-5 py-3 text-right font-mono tabular-nums">{c.credit_limit}</td>
                  <td className="px-5 py-3">Net {c.payment_terms}d</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'opportunities' && (
        <div className="grid gap-4 md:grid-cols-3">
          {(oppsQ.data?.data ?? []).map((o) => (
            <div key={o.id} className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <div className="text-xs font-bold uppercase text-indigo-600">{o.stage}</div>
              <div className="mt-1 font-display text-lg font-extrabold">{o.title}</div>
              <div className="mt-3 font-mono text-xl font-extrabold tabular-nums">{o.expected_value}</div>
              <div className="mt-1 text-xs font-semibold text-slate-500">Probability: {o.probability_pct}%</div>
            </div>
          ))}
        </div>
      )}

      {tab === 'tickets' && (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
              <tr>
                <th className="px-5 py-3.5">Ticket #</th>
                <th className="px-5 py-3.5">Subject</th>
                <th className="px-5 py-3.5">Priority</th>
                <th className="px-5 py-3.5">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(ticketsQ.data?.data ?? []).map((t) => (
                <tr key={t.id}>
                  <td className="px-5 py-3 font-mono font-bold text-rose-600">{t.ticket_number}</td>
                  <td className="px-5 py-3 font-semibold">{t.subject}</td>
                  <td className="px-5 py-3 text-xs font-bold">{t.priority}</td>
                  <td className="px-5 py-3 text-xs font-bold">{t.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
