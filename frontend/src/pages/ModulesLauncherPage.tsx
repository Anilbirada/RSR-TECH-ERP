import React from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowUpRight,
  Building2,
  Factory,
  FolderKanban,
  Landmark,
  LayoutDashboard,
  Package,
  Settings2,
  ShieldCheck,
  ShoppingCart,
  TrendingUp,
  Truck,
  Users,
} from 'lucide-react';
import { useAuthStore } from '../store/authStore';

const MODULES = [
  {
    name: 'CRM',
    subtitle: 'Leads, deals, customers, support tickets & pipeline',
    path: '/app/crm',
    icon: TrendingUp,
    gradient: 'from-purple-600 to-fuchsia-600',
    badge: 'Revenue',
  },
  {
    name: 'Sales Management',
    subtitle: 'Quotations, sales orders, deliveries, invoices & receipts',
    path: '/app/sales',
    icon: ShoppingCart,
    gradient: 'from-blue-600 to-cyan-600',
    badge: 'Order-to-Cash',
  },
  {
    name: 'Inventory & Warehouse',
    subtitle: 'Products, stock ledger, warehouses, store & MRP shortages',
    path: '/app/inventory',
    icon: Package,
    gradient: 'from-orange-500 to-amber-500',
    badge: 'Supply Chain',
  },
  {
    name: 'Procurement & Purchase',
    subtitle: 'Suppliers, PRs, RFQs, POs, GRNs & 3-way bill matching',
    path: '/app/procurement',
    icon: Truck,
    gradient: 'from-teal-600 to-emerald-600',
    badge: 'Procure-to-Pay',
  },
  {
    name: 'Manufacturing',
    subtitle: 'Work centres, BOMs, production orders, MES & Action Center',
    path: '/app/manufacturing',
    icon: Factory,
    gradient: 'from-pink-600 to-rose-600',
    badge: 'Production',
  },
  {
    name: 'HR & Payroll',
    subtitle: 'Employees, web punch attendance, leave, shifts & payroll',
    path: '/app/hr',
    icon: Users,
    gradient: 'from-emerald-600 to-green-600',
    badge: 'People',
  },
  {
    name: 'Finance & Accounting',
    subtitle: 'Chart of Accounts, double-entry journals, GL, P&L & Balance Sheet',
    path: '/app/finance',
    icon: Landmark,
    gradient: 'from-amber-600 to-yellow-600',
    badge: 'Core Financials',
  },
  {
    name: 'Project Management',
    subtitle: 'Projects, milestones, tasks, timesheets, budgets & defects',
    path: '/app/projects',
    icon: FolderKanban,
    gradient: 'from-indigo-600 to-violet-600',
    badge: 'Delivery',
  },
  {
    name: 'Administration & RBAC',
    subtitle: 'Users, granular roles, permissions, approvals & audit logs',
    path: '/app/admin',
    icon: ShieldCheck,
    gradient: 'from-slate-700 to-slate-900',
    badge: 'Governance',
  },
  {
    name: 'Organisation Management',
    subtitle: 'Multi-company setup, branches, departments & fiscal years',
    path: '/app/organisation',
    icon: Building2,
    gradient: 'from-sky-600 to-blue-700',
    badge: 'Enterprise',
  },
  {
    name: 'Tenant Console',
    subtitle: 'SMTP, WhatsApp, GST/E-Invoice, Meta Ads, Telephony & Billing',
    path: '/app/tenant-console',
    icon: Settings2,
    gradient: 'from-violet-600 to-purple-700',
    badge: 'Integrations',
  },
  {
    name: 'Executive Dashboard',
    subtitle: 'Real-time cross-module KPIs, financial trends & approvals',
    path: '/app/dashboard',
    icon: LayoutDashboard,
    gradient: 'from-blue-700 to-indigo-700',
    badge: 'BI & Analytics',
  },
];

export const ModulesLauncherPage: React.FC = () => {
  const { tenantName, companies, activeCompanyId } = useAuthStore();
  const activeCompany = companies.find((c) => c.id === activeCompanyId);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <span className="inline-flex items-center rounded-full bg-blue-50 px-3 py-1 text-xs font-bold text-blue-700 dark:bg-blue-950/60 dark:text-blue-300">
            Enterprise Workspace Launcher
          </span>
          <h1 className="mt-2 font-display text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
            Modules
          </h1>
          <p className="mt-1 text-sm font-medium text-slate-600 dark:text-slate-400">
            {tenantName || 'RSR TECH ERP'} · Active Entity:{' '}
            <span className="font-bold text-slate-900 dark:text-slate-100">
              {activeCompany ? `${activeCompany.legal_name} (${activeCompany.base_currency})` : 'Default Entity'}
            </span>
          </p>
        </div>
        <Link
          to="/app/dashboard"
          className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 px-4 py-2.5 text-sm font-bold text-white shadow-sm hover:opacity-95"
        >
          <LayoutDashboard className="h-4 w-4" />
          Open Executive Dashboard
        </Link>
      </div>

      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
        {MODULES.map((m) => {
          const Icon = m.icon;
          return (
            <Link
              key={m.path}
              to={m.path}
              className="group relative flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-xs transition-all duration-200 hover:-translate-y-0.5 hover:border-blue-300 hover:shadow-md dark:border-slate-800 dark:bg-slate-900 dark:hover:border-blue-700"
            >
              <div>
                <div className="flex items-start justify-between">
                  <div
                    className={`flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br ${m.gradient} text-white shadow-sm`}
                  >
                    <Icon className="h-6 w-6" />
                  </div>
                  <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-bold text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                    {m.badge}
                  </span>
                </div>
                <h2 className="mt-4 font-display text-lg font-extrabold text-slate-900 group-hover:text-blue-600 dark:text-white dark:group-hover:text-blue-400">
                  {m.name}
                </h2>
                <p className="mt-1 text-xs font-medium leading-relaxed text-slate-500 dark:text-slate-400">
                  {m.subtitle}
                </p>
              </div>
              <div className="mt-4 flex items-center gap-1 text-xs font-bold text-blue-600 opacity-80 group-hover:opacity-100 dark:text-blue-400">
                Launch module
                <ArrowUpRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
              </div>
            </Link>
          );
        })}
      </div>
    </div>
  );
};
