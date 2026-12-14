import React, { useState } from 'react';
import { Link, Outlet, useLocation, useNavigate } from 'react-router-dom';
import {
  Building2,
  ChevronLeft,
  ChevronRight,
  Factory,
  FolderKanban,
  Landmark,
  LayoutDashboard,
  LogOut,
  Moon,
  Package,
  Search,
  ShieldCheck,
  ShoppingCart,
  Sun,
  TrendingUp,
  Truck,
  Users,
} from 'lucide-react';
import { useAuthStore } from '../store/authStore';

const NAV_ITEMS = [
  { label: 'Organisation', path: '/app/organisation', icon: Building2, active: true, month: 'M01' },
  { label: 'Administration & RBAC', path: '/app/admin', icon: ShieldCheck, active: true, month: 'M10' },
  { label: 'Executive Dashboard', path: '/app/roadmap/M11', icon: LayoutDashboard, active: false, month: 'Month 9' },
  { label: 'Finance & Accounting', path: '/app/roadmap/M03', icon: Landmark, active: false, month: 'Month 3' },
  { label: 'Inventory & Warehouse', path: '/app/roadmap/M04', icon: Package, active: false, month: 'Month 4' },
  { label: 'Procurement & Purchase', path: '/app/roadmap/M06', icon: Truck, active: false, month: 'Month 4' },
  { label: 'Sales Management', path: '/app/roadmap/M05', icon: ShoppingCart, active: false, month: 'Month 5' },
  { label: 'CRM', path: '/app/roadmap/M09', icon: TrendingUp, active: false, month: 'Month 5' },
  { label: 'HR & Payroll', path: '/app/roadmap/M02', icon: Users, active: false, month: 'Month 6' },
  { label: 'Manufacturing', path: '/app/roadmap/M07', icon: Factory, active: false, month: 'Month 7' },
  { label: 'Projects', path: '/app/roadmap/M08', icon: FolderKanban, active: false, month: 'Month 7' },
];

export const TenantShell: React.FC = () => {
  const [collapsed, setCollapsed] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();
  const { tenantName, userName, companies, activeCompanyId, switchCompany, darkMode, toggleDarkMode, logout } =
    useAuthStore();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="flex min-h-screen bg-white text-slate-900 dark:bg-slate-950 dark:text-slate-50">
      {/* Collapsible Left Sidebar */}
      <aside
        className={`${
          collapsed ? 'w-20' : 'w-68'
        } flex flex-col border-r border-slate-200 bg-slate-50/70 transition-all duration-200 dark:border-slate-800 dark:bg-slate-900/70`}
      >
        <div className="flex h-16 items-center justify-between border-b border-slate-200 px-4 dark:border-slate-800">
          {!collapsed && (
            <div className="flex items-center gap-2.5">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-blue-600 to-indigo-600 font-display text-sm font-extrabold text-white shadow-sm">
                RSR
              </div>
              <div>
                <div className="font-display text-sm font-extrabold tracking-tight text-slate-900 dark:text-white">
                  RSR TECH ERP
                </div>
                <div className="text-[11px] font-medium text-slate-500">{tenantName || 'Enterprise Suite'}</div>
              </div>
            </div>
          )}
          <button
            onClick={() => setCollapsed(!collapsed)}
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-200/70 dark:hover:bg-slate-800"
            title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto p-3">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const isCurrent = location.pathname.startsWith(item.path);
            return (
              <Link
                key={item.path}
                to={item.path}
                className={`flex items-center justify-between rounded-xl px-3 py-2.5 text-sm font-semibold transition-all ${
                  isCurrent
                    ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow-sm'
                    : item.active
                    ? 'text-slate-700 hover:bg-white hover:shadow-xs dark:text-slate-200 dark:hover:bg-slate-800'
                    : 'text-slate-400 hover:bg-slate-100/80 dark:text-slate-500 dark:hover:bg-slate-800/50'
                }`}
              >
                <span className="flex items-center gap-3">
                  <Icon className="h-4 w-4 shrink-0" />
                  {!collapsed && <span>{item.label}</span>}
                </span>
                {!collapsed && !item.active && (
                  <span className="rounded-full bg-slate-200/80 px-2 py-0.5 text-[10px] font-bold text-slate-600 dark:bg-slate-800 dark:text-slate-400">
                    {item.month}
                  </span>
                )}
              </Link>
            );
          })}
        </nav>
      </aside>

      {/* Main Content Area */}
      <div className="flex flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-slate-200 bg-white/95 px-6 backdrop-blur dark:border-slate-800 dark:bg-slate-950/95">
          <div className="flex items-center gap-3">
            <div className="relative hidden md:block">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <input
                type="text"
                placeholder="Global search (Ctrl+K)..."
                className="w-72 rounded-xl border border-slate-200 bg-slate-50 py-2 pl-9 pr-4 text-sm font-medium text-slate-700 outline-none focus:border-blue-500 focus:bg-white dark:border-slate-800 dark:bg-slate-900 dark:text-slate-200"
              />
            </div>
          </div>

          <div className="flex items-center gap-3">
            {/* Live Company Switcher */}
            {companies.length > 0 && (
              <div className="flex items-center gap-2 rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 dark:border-slate-800 dark:bg-slate-900">
                <Building2 className="h-4 w-4 text-blue-600" />
                <select
                  aria-label="Active Company"
                  value={activeCompanyId ?? ''}
                  onChange={(e) => switchCompany(Number(e.target.value))}
                  className="bg-transparent text-sm font-bold text-slate-800 outline-none dark:text-slate-100"
                >
                  {companies.map((c) => (
                    <option key={c.id} value={c.id} className="text-slate-900">
                      {c.legal_name} ({c.base_currency})
                    </option>
                  ))}
                </select>
              </div>
            )}

            <button
              onClick={toggleDarkMode}
              className="rounded-xl border border-slate-200 p-2 text-slate-600 hover:bg-slate-100 dark:border-slate-800 dark:text-slate-300 dark:hover:bg-slate-800"
              title="Toggle Light / Dark theme"
            >
              {darkMode ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>

            <div className="hidden text-right sm:block">
              <div className="text-sm font-bold text-slate-900 dark:text-white">{userName}</div>
              <div className="text-xs font-medium text-slate-500">Authorised Session</div>
            </div>

            <button
              onClick={handleLogout}
              className="flex items-center gap-1.5 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-bold text-rose-700 hover:bg-rose-100 dark:border-rose-900/50 dark:bg-rose-950/50 dark:text-rose-300"
            >
              <LogOut className="h-3.5 w-3.5" />
              Logout
            </button>
          </div>
        </header>

        <main className="flex-1 p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
