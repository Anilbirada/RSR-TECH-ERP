import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  AlertTriangle,
  ArrowUpRight,
  Boxes,
  CheckCircle2,
  ClipboardCheck,
  Download,
  Factory,
  FolderKanban,
  Landmark,
  Scale,
  ShoppingCart,
  TrendingDown,
  TrendingUp,
  Truck,
  Users,
  Wallet,
} from 'lucide-react';
import { apiFetch } from '../lib/api';
import { useAuthStore } from '../store/authStore';

interface ExecutiveKpis {
  as_of_date: string | null;
  total_revenue: string;
  total_expenses: string;
  net_profit: string;
  cash_and_bank: string;
  open_sales_orders: number;
  open_purchase_orders: number;
  open_production_orders: number;
  outstanding_invoices: number;
  accounts_receivable: string;
  accounts_payable: string;
  inventory_valuation: string;
  low_stock_items: number;
  open_leads: number;
  crm_pipeline_value: string;
  total_employees: number;
  active_projects: number;
  pending_approvals: number;
  trial_balance_ok: boolean;
}

export const ExecutiveDashboardPage: React.FC = () => {
  const [asOfDate, setAsOfDate] = useState('');
  const { accessToken, activeCompanyId } = useAuthStore();
  const enabled = !!accessToken && !!activeCompanyId;

  const dashQ = useQuery({
    queryKey: ['reports', 'executive', activeCompanyId, asOfDate],
    queryFn: () => {
      const qs = asOfDate ? `?as_of_date=${asOfDate}` : '';
      return apiFetch<ExecutiveKpis>(`/api/v1/reports/executive-dashboard${qs}`, {
        token: accessToken,
        companyId: activeCompanyId,
      });
    },
    enabled,
  });

  const handleExportCsv = async () => {
    if (!accessToken || !activeCompanyId) return;
    const qs = asOfDate ? `?as_of_date=${asOfDate}` : '';
    const res = await fetch(`/api/v1/reports/export/executive-summary.csv${qs}`, {
      headers: { Authorization: `Bearer ${accessToken}`, 'X-Company-Id': String(activeCompanyId) },
    });
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'rsr_executive_summary.csv';
    a.click();
    URL.revokeObjectURL(url);
  };

  const k = dashQ.data?.data;

  const cards = [
    { label: 'Total Revenue', val: k?.total_revenue ?? '0.0000', grad: 'from-emerald-600 to-teal-500', icon: TrendingUp, to: '/app/finance' },
    { label: 'Net Profit', val: k?.net_profit ?? '0.0000', grad: 'from-blue-600 to-indigo-600', icon: Scale, to: '/app/finance' },
    { label: 'Total Expenses', val: k?.total_expenses ?? '0.0000', grad: 'from-rose-600 to-pink-500', icon: TrendingDown, to: '/app/finance' },
    { label: 'Cash & Bank', val: k?.cash_and_bank ?? '0.0000', grad: 'from-cyan-600 to-blue-500', icon: Landmark, to: '/app/finance' },
    { label: 'Accounts Receivable', val: k?.accounts_receivable ?? '0.0000', grad: 'from-emerald-500 to-green-600', icon: Wallet, to: '/app/sales' },
    { label: 'Accounts Payable', val: k?.accounts_payable ?? '0.0000', grad: 'from-amber-500 to-orange-600', icon: Wallet, to: '/app/procurement' },
    { label: 'Inventory Valuation', val: k?.inventory_valuation ?? '0.0000', grad: 'from-violet-600 to-purple-500', icon: Boxes, to: '/app/inventory' },
    { label: 'CRM Pipeline Value', val: k?.crm_pipeline_value ?? '0.0000', grad: 'from-indigo-600 to-blue-600', icon: TrendingUp, to: '/app/crm' },
    { label: 'Open Sales Orders', val: k?.open_sales_orders ?? 0, grad: 'from-blue-500 to-cyan-500', icon: ShoppingCart, to: '/app/sales' },
    { label: 'Open Purchase Orders', val: k?.open_purchase_orders ?? 0, grad: 'from-amber-500 to-yellow-500', icon: Truck, to: '/app/procurement' },
    { label: 'Open Production Orders', val: k?.open_production_orders ?? 0, grad: 'from-purple-600 to-fuchsia-500', icon: Factory, to: '/app/manufacturing' },
    { label: 'Low-Stock Alerts', val: k?.low_stock_items ?? 0, grad: 'from-rose-500 to-orange-500', icon: AlertTriangle, to: '/app/inventory' },
    { label: 'Active Employees', val: k?.total_employees ?? 0, grad: 'from-teal-600 to-emerald-500', icon: Users, to: '/app/hr' },
    { label: 'Active Projects', val: k?.active_projects ?? 0, grad: 'from-indigo-500 to-violet-600', icon: FolderKanban, to: '/app/projects' },
    { label: 'Open CRM Leads', val: k?.open_leads ?? 0, grad: 'from-sky-500 to-blue-600', icon: Users, to: '/app/crm' },
    { label: 'Pending Approvals', val: k?.pending_approvals ?? 0, grad: 'from-rose-600 to-red-500', icon: ClipboardCheck, to: '/app/admin' },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
            Global Executive Dashboard
          </h1>
          <p className="mt-1 text-sm font-medium text-slate-500">
            Real-time cross-module KPIs calculated directly from authorised MySQL 8.4 LTS ledgers. Click any card to drill down.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          {k && (
            <span className="inline-flex items-center gap-1.5 rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs font-extrabold text-emerald-700">
              <CheckCircle2 className="h-4 w-4" />
              {k.trial_balance_ok ? 'GL BALANCED' : 'GL ALERT'}
            </span>
          )}
          <input
            type="date"
            aria-label="As of date filter"
            value={asOfDate}
            onChange={(e) => setAsOfDate(e.target.value)}
            className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-bold text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
          />
          <button
            onClick={handleExportCsv}
            className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 px-4 py-2 text-xs font-extrabold text-white shadow-sm hover:opacity-95"
          >
            <Download className="h-4 w-4" /> Export CSV
          </button>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {cards.map((c) => {
          const Icon = c.icon;
          return (
            <Link
              key={c.label}
              to={c.to}
              className="group overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm transition hover:-translate-y-0.5 hover:shadow-md dark:border-slate-800 dark:bg-slate-900"
            >
              <div className={`h-1.5 bg-gradient-to-r ${c.grad}`} />
              <div className="flex items-start justify-between p-5">
                <div>
                  <div className="text-xs font-bold uppercase tracking-wider text-slate-500">{c.label}</div>
                  <div className="mt-2 font-mono text-2xl font-extrabold tabular-nums text-slate-900 dark:text-white">
                    {c.val}
                  </div>
                </div>
                <div className={`flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br ${c.grad} text-white`}>
                  <Icon className="h-5 w-5" />
                </div>
              </div>
              <div className="flex items-center justify-end px-5 pb-3 text-[11px] font-bold text-blue-600 opacity-0 transition group-hover:opacity-100">
                Drill down <ArrowUpRight className="ml-0.5 h-3 w-3" />
              </div>
            </Link>
          );
        })}
      </div>
    </div>
  );
};
