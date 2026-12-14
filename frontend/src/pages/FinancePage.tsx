import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { CheckCircle2, Landmark, Plus, RotateCcw, Scale, Sparkles, TrendingDown, TrendingUp } from 'lucide-react';
import { apiFetch } from '../lib/api';
import { useAuthStore } from '../store/authStore';

interface AccountRow {
  id: number;
  code: string;
  name: string;
  account_type: string;
  is_control_account: boolean;
  currency_code: string;
}

interface JournalRow {
  id: number;
  entry_number: string;
  posting_date: string;
  source_module: string;
  total_debit: string;
  total_credit: string;
  status: string;
  narration?: string;
}

export const FinancePage: React.FC = () => {
  const [tab, setTab] = useState<'coa' | 'journals' | 'reports' | 'assets'>('coa');
  const [accCode, setAccCode] = useState('');
  const [accName, setAccName] = useState('');
  const [accType, setAccType] = useState('EXPENSE');

  // Double-Entry Journal Voucher state
  const [postingDate, setPostingDate] = useState(new Date().toISOString().slice(0, 10));
  const [narration, setNarration] = useState('');
  const [drAccountId, setDrAccountId] = useState('');
  const [crAccountId, setCrAccountId] = useState('');
  const [amount, setAmount] = useState('');
  const [formError, setFormError] = useState<string | null>(null);

  const { accessToken, activeCompanyId } = useAuthStore();
  const qc = useQueryClient();
  const enabled = !!accessToken && !!activeCompanyId;

  const dashQ = useQuery({
    queryKey: ['finance', 'dashboard', activeCompanyId],
    queryFn: () =>
      apiFetch<{
        total_revenue: string;
        total_expenses: string;
        net_profit: string;
        total_assets: string;
        total_liabilities: string;
        posted_journals: number;
        trial_balance_ok: boolean;
      }>('/api/v1/finance/dashboard', { token: accessToken, companyId: activeCompanyId }),
    enabled,
  });

  const coaQ = useQuery({
    queryKey: ['finance', 'accounts', activeCompanyId],
    queryFn: () => apiFetch<AccountRow[]>('/api/v1/finance/accounts', { token: accessToken, companyId: activeCompanyId }),
    enabled,
  });

  const journalsQ = useQuery({
    queryKey: ['finance', 'journals', activeCompanyId],
    queryFn: () => apiFetch<JournalRow[]>('/api/v1/finance/journal-entries', { token: accessToken, companyId: activeCompanyId }),
    enabled,
  });

  const tbQ = useQuery({
    queryKey: ['finance', 'tb', activeCompanyId],
    queryFn: () =>
      apiFetch<{
        rows: Array<{ code: string; name: string; account_type: string; debit: string; credit: string; net_balance: string }>;
        total_debit: string;
        total_credit: string;
        difference: string;
        is_balanced: boolean;
      }>('/api/v1/finance/reports/trial-balance', { token: accessToken, companyId: activeCompanyId }),
    enabled,
  });

  const assetsQ = useQuery({
    queryKey: ['finance', 'assets', activeCompanyId],
    queryFn: () =>
      apiFetch<Array<{ id: number; asset_code: string; name: string; category_name: string; acquisition_cost: string; accumulated_dep: string; net_book_value: string; status: string }>>(
        '/api/v1/finance/fixed-assets',
        { token: accessToken, companyId: activeCompanyId }
      ),
    enabled,
  });

  const invalidateAll = () => qc.invalidateQueries({ queryKey: ['finance'] });

  const seedCoa = useMutation({
    mutationFn: () =>
      apiFetch('/api/v1/finance/accounts/seed-standard-coa', {
        method: 'POST',
        token: accessToken,
        companyId: activeCompanyId,
      }),
    onSuccess: invalidateAll,
  });

  const createAcc = useMutation({
    mutationFn: () =>
      apiFetch('/api/v1/finance/accounts', {
        method: 'POST',
        token: accessToken,
        companyId: activeCompanyId,
        body: JSON.stringify({ code: accCode, name: accName, account_type: accType }),
      }),
    onSuccess: () => {
      setAccCode('');
      setAccName('');
      invalidateAll();
    },
  });

  const postJournal = useMutation({
    mutationFn: () =>
      apiFetch('/api/v1/finance/journal-entries', {
        method: 'POST',
        token: accessToken,
        companyId: activeCompanyId,
        body: JSON.stringify({
          posting_date: postingDate,
          narration,
          auto_post: true,
          lines: [
            { account_id: Number(drAccountId), debit_txn: amount },
            { account_id: Number(crAccountId), credit_txn: amount },
          ],
        }),
      }),
    onSuccess: () => {
      setNarration('');
      setAmount('');
      setFormError(null);
      invalidateAll();
    },
    onError: (e: unknown) => setFormError(e instanceof Error ? e.message : 'Failed to post journal'),
  });

  const reverseJournal = useMutation({
    mutationFn: (id: number) =>
      apiFetch(`/api/v1/finance/journal-entries/${id}/reverse`, {
        method: 'POST',
        token: accessToken,
        companyId: activeCompanyId,
        body: JSON.stringify({ reversal_date: new Date().toISOString().slice(0, 10), reason: 'Controlled reversal' }),
      }),
    onSuccess: invalidateAll,
  });

  const d = dashQ.data?.data;
  const accounts = coaQ.data?.data ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
            Finance & Accounting
          </h1>
          <p className="mt-1 text-sm font-medium text-slate-500">
            True double-entry General Ledger, immutable journal postings, financial statements, and fixed assets.
          </p>
        </div>
        {d && (
          <div className="flex items-center gap-2 rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-2 text-xs font-extrabold text-emerald-700">
            <CheckCircle2 className="h-4 w-4" />
            {d.trial_balance_ok ? 'GL IN EQUILIBRIUM (DIFF: 0.0000)' : 'GL IMBALANCE ALERT'}
          </div>
        )}
      </div>

      {/* Real-DB Financial KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: 'Total Revenue', val: d?.total_revenue ?? '0.0000', grad: 'from-emerald-600 to-teal-500', icon: TrendingUp },
          { label: 'Total Expenses', val: d?.total_expenses ?? '0.0000', grad: 'from-rose-600 to-pink-500', icon: TrendingDown },
          { label: 'Net Profit', val: d?.net_profit ?? '0.0000', grad: 'from-blue-600 to-indigo-600', icon: Scale },
          { label: 'Total Assets', val: d?.total_assets ?? '0.0000', grad: 'from-violet-600 to-purple-500', icon: Landmark },
        ].map((card) => {
          const Icon = card.icon;
          return (
            <div key={card.label} className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
              <div className={`h-1.5 bg-gradient-to-r ${card.grad}`} />
              <div className="flex items-center justify-between p-5">
                <div>
                  <div className="text-xs font-bold uppercase tracking-wider text-slate-500">{card.label}</div>
                  <div className="mt-2 font-mono text-2xl font-extrabold tabular-nums text-slate-900 dark:text-white">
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

      <div className="flex gap-2 border-b border-slate-200 dark:border-slate-800">
        {(
          [
            ['coa', 'Chart of Accounts'],
            ['journals', 'Journal Entries'],
            ['reports', 'Trial Balance & Statements'],
            ['assets', 'Fixed Assets'],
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

      {tab === 'coa' && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-slate-50/70 p-4 dark:border-slate-800 dark:bg-slate-900">
            <form
              onSubmit={(e) => {
                e.preventDefault();
                createAcc.mutate();
              }}
              className="flex flex-1 flex-wrap gap-2"
            >
              <input
                required
                placeholder="Code (e.g. 5500)"
                value={accCode}
                onChange={(e) => setAccCode(e.target.value)}
                className="w-36 rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold dark:border-slate-700 dark:bg-slate-800"
              />
              <input
                required
                placeholder="Account Name"
                value={accName}
                onChange={(e) => setAccName(e.target.value)}
                className="flex-1 rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold dark:border-slate-700 dark:bg-slate-800"
              />
              <select
                value={accType}
                onChange={(e) => setAccType(e.target.value)}
                className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-bold dark:border-slate-700 dark:bg-slate-800"
              >
                {['ASSET', 'LIABILITY', 'EQUITY', 'REVENUE', 'EXPENSE'].map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
              <button
                type="submit"
                className="flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 px-4 py-2 text-sm font-bold text-white"
              >
                <Plus className="h-4 w-4" /> Add Account
              </button>
            </form>
            <button
              onClick={() => seedCoa.mutate()}
              className="flex items-center gap-1.5 rounded-xl border border-indigo-200 bg-indigo-50 px-3.5 py-2 text-xs font-extrabold text-indigo-700 hover:bg-indigo-100"
            >
              <Sparkles className="h-4 w-4" /> Seed Standard Enterprise COA
            </button>
          </div>

          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
                <tr>
                  <th className="px-5 py-3.5">Code</th>
                  <th className="px-5 py-3.5">Account Name</th>
                  <th className="px-5 py-3.5">Type</th>
                  <th className="px-5 py-3.5">Control</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {accounts.map((a) => (
                  <tr key={a.id}>
                    <td className="px-5 py-3 font-mono font-bold text-blue-600">{a.code}</td>
                    <td className="px-5 py-3 font-semibold">{a.name}</td>
                    <td className="px-5 py-3">
                      <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-bold dark:bg-slate-800">{a.account_type}</span>
                    </td>
                    <td className="px-5 py-3 text-xs font-semibold text-slate-500">{a.is_control_account ? 'Sub-Ledger Control' : 'Standard'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'journals' && (
        <div className="space-y-5">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              postJournal.mutate();
            }}
            className="space-y-3 rounded-2xl border border-slate-200 bg-slate-50/70 p-5 dark:border-slate-800 dark:bg-slate-900"
          >
            <div className="font-display text-base font-extrabold">Post Balanced Double-Entry Journal</div>
            {formError && <div className="rounded-xl bg-rose-50 px-3 py-2 text-xs font-bold text-rose-700">{formError}</div>}
            <div className="grid gap-3 md:grid-cols-5">
              <input
                type="date"
                required
                value={postingDate}
                onChange={(e) => setPostingDate(e.target.value)}
                className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold dark:border-slate-700 dark:bg-slate-800"
              />
              <select
                required
                value={drAccountId}
                onChange={(e) => setDrAccountId(e.target.value)}
                className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold dark:border-slate-700 dark:bg-slate-800"
              >
                <option value="">Debit Account...</option>
                {accounts.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.code} - {a.name}
                  </option>
                ))}
              </select>
              <select
                required
                value={crAccountId}
                onChange={(e) => setCrAccountId(e.target.value)}
                className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold dark:border-slate-700 dark:bg-slate-800"
              >
                <option value="">Credit Account...</option>
                {accounts.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.code} - {a.name}
                  </option>
                ))}
              </select>
              <input
                type="number"
                step="0.0001"
                required
                placeholder="Amount (0.0000)"
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                className="rounded-xl border border-slate-300 bg-white px-3 py-2 font-mono text-sm font-semibold dark:border-slate-700 dark:bg-slate-800"
              />
              <button
                type="submit"
                className="rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 px-4 py-2 text-sm font-extrabold text-white"
              >
                Post to GL
              </button>
            </div>
            <input
              placeholder="Narration / Audit reference..."
              value={narration}
              onChange={(e) => setNarration(e.target.value)}
              className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-medium dark:border-slate-700 dark:bg-slate-800"
            />
          </form>

          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
                <tr>
                  <th className="px-5 py-3.5">Entry #</th>
                  <th className="px-5 py-3.5">Date</th>
                  <th className="px-5 py-3.5">Narration</th>
                  <th className="px-5 py-3.5 text-right">Debit</th>
                  <th className="px-5 py-3.5 text-right">Credit</th>
                  <th className="px-5 py-3.5">Status</th>
                  <th className="px-5 py-3.5">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {(journalsQ.data?.data ?? []).map((j) => (
                  <tr key={j.id}>
                    <td className="px-5 py-3 font-mono font-bold text-blue-600">{j.entry_number}</td>
                    <td className="px-5 py-3 font-mono text-xs">{j.posting_date}</td>
                    <td className="px-5 py-3 text-slate-600 dark:text-slate-300">{j.narration || '-'}</td>
                    <td className="px-5 py-3 text-right font-mono font-semibold tabular-nums">{j.total_debit}</td>
                    <td className="px-5 py-3 text-right font-mono font-semibold tabular-nums">{j.total_credit}</td>
                    <td className="px-5 py-3">
                      <span className="rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-bold text-emerald-700">{j.status}</span>
                    </td>
                    <td className="px-5 py-3">
                      {j.status === 'POSTED' && (
                        <button
                          onClick={() => reverseJournal.mutate(j.id)}
                          className="inline-flex items-center gap-1 rounded-lg bg-amber-50 px-2.5 py-1 text-xs font-bold text-amber-700 hover:bg-amber-100"
                        >
                          <RotateCcw className="h-3 w-3" /> Reverse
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

      {tab === 'reports' && (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4 dark:border-slate-800">
            <div className="font-display text-lg font-extrabold">Live Trial Balance</div>
            <div className="font-mono text-xs font-bold text-emerald-600">
              Total Dr: {tbQ.data?.data.total_debit ?? '0.0000'} | Total Cr: {tbQ.data?.data.total_credit ?? '0.0000'}
            </div>
          </div>
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
              <tr>
                <th className="px-5 py-3.5">Code</th>
                <th className="px-5 py-3.5">Account</th>
                <th className="px-5 py-3.5">Type</th>
                <th className="px-5 py-3.5 text-right">Debit</th>
                <th className="px-5 py-3.5 text-right">Credit</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(tbQ.data?.data.rows ?? []).map((r) => (
                <tr key={r.code}>
                  <td className="px-5 py-3 font-mono font-bold text-blue-600">{r.code}</td>
                  <td className="px-5 py-3 font-semibold">{r.name}</td>
                  <td className="px-5 py-3 text-xs font-bold text-slate-500">{r.account_type}</td>
                  <td className="px-5 py-3 text-right font-mono tabular-nums">{r.debit}</td>
                  <td className="px-5 py-3 text-right font-mono tabular-nums">{r.credit}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'assets' && (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
              <tr>
                <th className="px-5 py-3.5">Code</th>
                <th className="px-5 py-3.5">Asset</th>
                <th className="px-5 py-3.5 text-right">Cost</th>
                <th className="px-5 py-3.5 text-right">Accum Dep</th>
                <th className="px-5 py-3.5 text-right">Net Book Value</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(assetsQ.data?.data ?? []).map((fa) => (
                <tr key={fa.id}>
                  <td className="px-5 py-3 font-mono font-bold">{fa.asset_code}</td>
                  <td className="px-5 py-3 font-semibold">{fa.name}</td>
                  <td className="px-5 py-3 text-right font-mono tabular-nums">{fa.acquisition_cost}</td>
                  <td className="px-5 py-3 text-right font-mono tabular-nums">{fa.accumulated_dep}</td>
                  <td className="px-5 py-3 text-right font-mono font-bold tabular-nums">{fa.net_book_value}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
