import React, { useEffect, useMemo, useState } from 'react';
import { Link, Outlet, useLocation, useNavigate } from 'react-router-dom';
import {
  Building2,
  CheckSquare,
  ChevronLeft,
  ChevronRight,
  Compass,
  Factory,
  FolderKanban,
  GitBranch,
  Grid2x2,
  Landmark,
  Layers,
  LayoutDashboard,
  LogOut,
  Moon,
  Package,
  Plus,
  Search,
  Settings2,
  ShieldCheck,
  ShoppingCart,
  Sun,
  TrendingUp,
  Truck,
  Upload,
  Users,
  X,
} from 'lucide-react';
import { apiFetch } from '../lib/api';
import { ExperienceMode, useAuthStore } from '../store/authStore';

const WORKSPACE_ITEMS = [
  { label: 'Modules', path: '/app/modules', icon: Grid2x2 },
  { label: 'Executive Dashboard', path: '/app/dashboard', icon: LayoutDashboard },
  { label: 'Work & Approvals', path: '/app/work-centre', icon: CheckSquare },
  { label: 'Workflow Builder', path: '/app/workflows', icon: GitBranch },
  { label: 'Industry Templates', path: '/app/industry-templates', icon: Layers },
  { label: 'Import Centre', path: '/app/import-centre', icon: Upload },
  { label: 'Tenant Console', path: '/app/tenant-console', icon: Settings2 },
];

const NAV_ITEMS = [
  { label: 'CRM', path: '/app/crm', icon: TrendingUp },
  { label: 'Sales Management', path: '/app/sales', icon: ShoppingCart },
  { label: 'Inventory & Warehouse', path: '/app/inventory', icon: Package },
  { label: 'Procurement & Purchase', path: '/app/procurement', icon: Truck },
  { label: 'Manufacturing', path: '/app/manufacturing', icon: Factory },
  { label: 'HR & Payroll', path: '/app/hr', icon: Users },
  { label: 'Finance & Accounting', path: '/app/finance', icon: Landmark },
  { label: 'Projects', path: '/app/projects', icon: FolderKanban },
  { label: 'Organisation', path: '/app/organisation', icon: Building2 },
  { label: 'Administration & RBAC', path: '/app/admin', icon: ShieldCheck },
];

const QUICK_CREATE_ACTIONS = [
  { label: 'New Sales Order', path: '/app/sales', tag: 'Sales' },
  { label: 'New Purchase Order', path: '/app/procurement', tag: 'Procurement' },
  { label: 'New Product / Warehouse', path: '/app/inventory', tag: 'Inventory' },
  { label: 'New Journal Entry', path: '/app/finance', tag: 'Finance' },
  { label: 'New Production Order', path: '/app/manufacturing', tag: 'Manufacturing' },
  { label: 'New CRM Lead', path: '/app/crm', tag: 'CRM' },
  { label: 'Add Employee', path: '/app/hr', tag: 'HR & Payroll' },
  { label: 'New Project', path: '/app/projects', tag: 'Projects' },
];

const BEGINNER_GUIDES: Record<string, { tip: string; nextLabel: string; nextPath: string }> = {
  '/app/modules': {
    tip: 'Step 1: Pick your industry template or click any module card below to begin daily operations.',
    nextLabel: 'Configure Industry Template',
    nextPath: '/app/industry-templates',
  },
  '/app/dashboard': {
    tip: 'Executive Dashboard shows live MySQL totals across Revenue, Profit, Stock, Leads, and Approvals.',
    nextLabel: 'Open Work & Approvals',
    nextPath: '/app/work-centre',
  },
  '/app/inventory': {
    tip: 'Create Warehouses first, add Products with SKUs, then check Stock Balances and MRP Shortages.',
    nextLabel: 'Go to Procurement',
    nextPath: '/app/procurement',
  },
  '/app/procurement': {
    tip: 'Register a Supplier, issue a Purchase Order, and record a Goods Receipt to automatically update stock.',
    nextLabel: 'Review Finance AP',
    nextPath: '/app/finance',
  },
  '/app/sales': {
    tip: 'Create a Sales Order, confirm delivery to deduct inventory, then post an Invoice to update Accounting.',
    nextLabel: 'Open CRM Pipeline',
    nextPath: '/app/crm',
  },
  '/app/finance': {
    tip: 'All journals enforce double-entry balance (Debits = Credits). Posted entries are immutable and audited.',
    nextLabel: 'Check Executive KPIs',
    nextPath: '/app/dashboard',
  },
  '/app/manufacturing': {
    tip: 'Follow the 8-stage MFG FLOW bar: set up Work Centers & BOMs, then create and release Production Orders.',
    nextLabel: 'Check MRP Shortages',
    nextPath: '/app/inventory',
  },
  '/app/hr': {
    tip: 'Register Employees, log Attendance or Leave applications, and process monthly Payroll with GL posting.',
    nextLabel: 'View Pending Approvals',
    nextPath: '/app/work-centre',
  },
};

interface SearchHit {
  category: string;
  id: number;
  title: string;
  subtitle: string;
  path: string;
}

export const TenantShell: React.FC = () => {
  const [collapsed, setCollapsed] = useState(false);
  const [cmdOpen, setCmdOpen] = useState(false);
  const [cmdQuery, setCmdQuery] = useState('');
  const [searchCat, setSearchCat] = useState<string>('');
  const [liveHits, setLiveHits] = useState<SearchHit[]>([]);
  const [searching, setSearching] = useState(false);
  const [recentSearches, setRecentSearches] = useState<string[]>(() => {
    try {
      return JSON.parse(localStorage.getItem('rsr_recent_searches') || '[]');
    } catch {
      return [];
    }
  });
  const [createOpen, setCreateOpen] = useState(false);
  const [clockText, setClockText] = useState(() =>
    new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
  );

  const location = useLocation();
  const navigate = useNavigate();
  const {
    accessToken,
    tenantName,
    userName,
    companies,
    activeCompanyId,
    switchCompany,
    darkMode,
    toggleDarkMode,
    experienceMode,
    setExperienceMode,
    logout,
  } = useAuthStore();

  const activeCompany = companies.find((c) => c.id === activeCompanyId);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setCmdOpen((prev) => !prev);
      } else if (e.key === 'Escape') {
        setCmdOpen(false);
        setCreateOpen(false);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    const timer = window.setInterval(() => {
      setClockText(new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }));
    }, 30000);
    return () => {
      window.removeEventListener('keydown', onKeyDown);
      window.clearInterval(timer);
    };
  }, []);

  // Live Permission-Aware Universal Business Search against MySQL
  useEffect(() => {
    if (!cmdOpen || cmdQuery.trim().length < 2 || !accessToken || !activeCompanyId) {
      setLiveHits([]);
      return;
    }
    const handle = window.setTimeout(async () => {
      setSearching(true);
      try {
        const params = new URLSearchParams({ q: cmdQuery.trim() });
        if (searchCat) params.set('category', searchCat);
        const res = await apiFetch<{ results: SearchHit[] }>(`/api/v1/search?${params.toString()}`, {
          token: accessToken,
          companyId: activeCompanyId,
        });
        setLiveHits(res.data?.results || []);
      } catch {
        setLiveHits([]);
      } finally {
        setSearching(false);
      }
    }, 220);
    return () => window.clearTimeout(handle);
  }, [cmdOpen, cmdQuery, searchCat, accessToken, activeCompanyId]);

  const allNavItems = useMemo(() => [...WORKSPACE_ITEMS, ...NAV_ITEMS], []);
  const currentNav = allNavItems.find((item) => location.pathname.startsWith(item.path));
  const currentGuide = BEGINNER_GUIDES[currentNav?.path || ''];

  const filteredNavItems = useMemo(() => {
    const q = cmdQuery.trim().toLowerCase();
    const combined = [
      ...allNavItems.map((i) => ({ label: i.label, path: i.path, tag: 'Module' })),
      ...QUICK_CREATE_ACTIONS,
    ];
    if (!q) return combined;
    return combined.filter((i) => i.label.toLowerCase().includes(q) || i.tag.toLowerCase().includes(q));
  }, [allNavItems, cmdQuery]);

  const selectResult = (path: string, queryToSave?: string) => {
    if (queryToSave && queryToSave.trim().length >= 2) {
      const next = [queryToSave.trim(), ...recentSearches.filter((r) => r !== queryToSave.trim())].slice(0, 5);
      setRecentSearches(next);
      localStorage.setItem('rsr_recent_searches', JSON.stringify(next));
    }
    setCmdOpen(false);
    setCmdQuery('');
    navigate(path);
  };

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
            <Link to="/app/modules" className="flex items-center gap-2.5">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-blue-600 to-indigo-600 font-display text-sm font-extrabold text-white shadow-sm">
                RSR
              </div>
              <div>
                <div className="font-display text-sm font-extrabold tracking-tight text-slate-900 dark:text-white">
                  RSR TECH ERP
                </div>
                <div className="text-[11px] font-medium text-slate-500">{tenantName || 'Enterprise Suite'}</div>
              </div>
            </Link>
          )}
          <button
            onClick={() => setCollapsed(!collapsed)}
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-200/70 dark:hover:bg-slate-800"
            title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
        </div>

        <nav className="flex-1 space-y-4 overflow-y-auto p-3">
          <div className="space-y-1">
            {!collapsed && (
              <div className="px-3 pb-1 text-[10px] font-extrabold uppercase tracking-wider text-slate-400">
                Workspace
              </div>
            )}
            {WORKSPACE_ITEMS.map((item) => {
              const Icon = item.icon;
              const isCurrent = location.pathname.startsWith(item.path);
              return (
                <Link
                  key={item.path}
                  to={item.path}
                  className={`flex items-center gap-3 rounded-xl px-3 py-2 text-sm font-semibold transition-all ${
                    isCurrent
                      ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow-sm'
                      : 'text-slate-700 hover:bg-white hover:shadow-xs dark:text-slate-200 dark:hover:bg-slate-800'
                  }`}
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  {!collapsed && <span>{item.label}</span>}
                </Link>
              );
            })}
          </div>

          <div className="space-y-1">
            {!collapsed && (
              <div className="px-3 pb-1 text-[10px] font-extrabold uppercase tracking-wider text-slate-400">
                Enterprise Modules
              </div>
            )}
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              const isCurrent = location.pathname.startsWith(item.path);
              return (
                <Link
                  key={item.path}
                  to={item.path}
                  className={`flex items-center gap-3 rounded-xl px-3 py-2 text-sm font-semibold transition-all ${
                    isCurrent
                      ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow-sm'
                      : 'text-slate-700 hover:bg-white hover:shadow-xs dark:text-slate-200 dark:hover:bg-slate-800'
                  }`}
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  {!collapsed && <span>{item.label}</span>}
                </Link>
              );
            })}
          </div>
        </nav>

        {!collapsed && (
          <div className="border-t border-slate-200 p-3 dark:border-slate-800">
            <div className="rounded-xl bg-white p-3 shadow-xs dark:bg-slate-950">
              <div className="flex items-center justify-between text-xs font-bold">
                <span className="flex items-center gap-1.5 text-slate-800 dark:text-slate-200">
                  <span className="h-2 w-2 rounded-full bg-emerald-500" />
                  RSR TECH ERP
                </span>
                <span className="rounded-full bg-blue-50 px-2 py-0.5 text-[10px] font-bold uppercase text-blue-700">
                  {experienceMode}
                </span>
              </div>
              <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                <div className="h-full w-1/6 rounded-full bg-gradient-to-r from-blue-600 to-indigo-600" />
              </div>
              <div className="mt-1.5 flex items-center justify-between text-[11px] font-medium text-slate-500">
                <span>Multi-Tenant Active</span>
                <Link to="/app/tenant-console" className="font-bold text-blue-600 hover:underline">
                  Console
                </Link>
              </div>
            </div>
          </div>
        )}
      </aside>

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-slate-200 bg-white/95 px-6 backdrop-blur dark:border-slate-800 dark:bg-slate-950/95">
          <div className="flex items-center gap-4">
            <div className="hidden items-center gap-1.5 text-xs font-semibold text-slate-500 xl:flex">
              <Link to="/app/modules" className="hover:text-blue-600">
                Workspaces
              </Link>
              <span>/</span>
              <span className="font-bold text-slate-900 dark:text-white">
                {currentNav?.label || 'RSR TECH ERP'}
              </span>
            </div>

            {/* Universal Business Search Trigger */}
            <button
              onClick={() => setCmdOpen(true)}
              className="hidden items-center justify-between gap-6 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm font-medium text-slate-500 hover:border-blue-400 hover:bg-white md:flex dark:border-slate-800 dark:bg-slate-900 dark:text-slate-400"
            >
              <span className="flex items-center gap-2">
                <Search className="h-4 w-4 text-slate-400" />
                <span>Universal search (customers, SKUs, orders...)</span>
              </span>
              <kbd className="rounded-md border border-slate-300 bg-white px-1.5 py-0.5 text-[10px] font-bold text-slate-600 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300">
                Ctrl K
              </kbd>
            </button>
          </div>

          <div className="flex items-center gap-2.5">
            {/* Three-Level UX Mode Switcher */}
            <div
              className="hidden items-center rounded-xl border border-slate-200 bg-slate-50 p-0.5 lg:flex dark:border-slate-800 dark:bg-slate-900"
              title="Switch UX Level (never overrides RBAC permissions)"
            >
              {(
                [
                  ['beginner', 'Beginner'],
                  ['professional', 'Pro'],
                  ['enterprise', 'Enterprise'],
                ] as Array<[ExperienceMode, string]>
              ).map(([mode, label]) => (
                <button
                  key={mode}
                  onClick={() => setExperienceMode(mode)}
                  className={`rounded-lg px-2.5 py-1 text-[11px] font-bold transition-all ${
                    experienceMode === mode
                      ? 'bg-white text-blue-700 shadow-xs dark:bg-slate-800 dark:text-blue-300'
                      : 'text-slate-500 hover:text-slate-800 dark:text-slate-400'
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>

            {/* Quick Create Dropdown */}
            <div className="relative">
              <button
                onClick={() => setCreateOpen((o) => !o)}
                className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 px-3.5 py-2 text-xs font-bold text-white shadow-xs hover:opacity-95"
              >
                <Plus className="h-3.5 w-3.5" />
                Create
              </button>
              {createOpen && (
                <div className="absolute right-0 mt-2 w-60 rounded-2xl border border-slate-200 bg-white p-2 shadow-lg dark:border-slate-800 dark:bg-slate-900">
                  {QUICK_CREATE_ACTIONS.map((a) => (
                    <button
                      key={a.label}
                      onClick={() => {
                        setCreateOpen(false);
                        navigate(a.path);
                      }}
                      className="flex w-full items-center justify-between rounded-xl px-3 py-2 text-left text-xs font-bold text-slate-700 hover:bg-blue-50 hover:text-blue-700 dark:text-slate-200 dark:hover:bg-slate-800"
                    >
                      <span>{a.label}</span>
                      <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] text-slate-500 dark:bg-slate-800">
                        {a.tag}
                      </span>
                    </button>
                  ))}
                </div>
              )}
            </div>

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
              className="rounded-xl border border-slate-200 p-2 text-slate-600 hover:bg-red-50 hover:text-red-600 dark:border-slate-800 dark:text-slate-300 dark:hover:bg-red-950"
              title="Sign Out"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </header>

        <main className="flex-1 bg-slate-50/40 p-6 dark:bg-slate-950">
          {/* Beginner Mode Contextual Guided Banner */}
          {experienceMode === 'beginner' && currentGuide && (
            <div className="mb-5 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-blue-200 bg-gradient-to-r from-blue-50 via-indigo-50 to-violet-50 px-5 py-3.5 dark:border-blue-900/60 dark:from-blue-950/50 dark:to-indigo-950/50">
              <div className="flex items-center gap-3">
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-blue-600 text-white">
                  <Compass className="h-5 w-5" />
                </div>
                <div>
                  <div className="text-[11px] font-extrabold uppercase tracking-wider text-blue-700 dark:text-blue-300">
                    Beginner Mode · Guided Next Step
                  </div>
                  <div className="text-sm font-semibold text-slate-800 dark:text-slate-100">{currentGuide.tip}</div>
                </div>
              </div>
              <Link
                to={currentGuide.nextPath}
                className="rounded-xl bg-blue-600 px-3.5 py-2 text-xs font-bold text-white shadow-xs hover:bg-blue-700"
              >
                {currentGuide.nextLabel} →
              </Link>
            </div>
          )}

          <Outlet />
        </main>

        {/* Bottom Enterprise Status Bar */}
        <footer className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200 bg-white px-6 py-2 text-[11px] font-semibold text-slate-500 dark:border-slate-800 dark:bg-slate-950">
          <div className="flex items-center gap-3">
            <span className="flex items-center gap-1.5 text-emerald-600">
              <span className="h-2 w-2 rounded-full bg-emerald-500" />
              MySQL Live
            </span>
            <span>|</span>
            <span>Tenant: {tenantName || 'RSR TECH ERP'}</span>
            {activeCompany && (
              <>
                <span>|</span>
                <span>Entity: {activeCompany.legal_name} ({activeCompany.base_currency})</span>
              </>
            )}
          </div>
          <div className="flex items-center gap-4">
            <Link to="/app/work-centre" className="hover:text-blue-600">
              Work Centre
            </Link>
            <Link to="/app/admin" className="hover:text-blue-600">
              Audit Logs
            </Link>
            <button onClick={() => setCmdOpen(true)} className="hover:text-blue-600">
              Shortcut: Ctrl K
            </button>
            <span>{clockText}</span>
          </div>
        </footer>
      </div>

      {/* Ctrl+K Permission-Aware Universal Business Search Modal */}
      {cmdOpen && (
        <div
          className="fixed inset-0 z-50 flex items-start justify-center bg-slate-950/50 pt-20 backdrop-blur-xs"
          onClick={() => setCmdOpen(false)}
        >
          <div
            className="w-full max-w-2xl rounded-2xl border border-slate-200 bg-white p-4 shadow-2xl dark:border-slate-800 dark:bg-slate-900"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center gap-2 border-b border-slate-200 pb-3 dark:border-slate-800">
              <Search className="h-4 w-4 text-blue-600" />
              <input
                autoFocus
                value={cmdQuery}
                onChange={(e) => setCmdQuery(e.target.value)}
                placeholder="Search employees, customers, suppliers, SKUs, POs, SOs, invoices, projects..."
                className="flex-1 bg-transparent text-sm font-semibold text-slate-900 outline-none dark:text-white"
              />
              <button onClick={() => setCmdOpen(false)} className="rounded-lg p-1 text-slate-400 hover:text-slate-700">
                <X className="h-4 w-4" />
              </button>
            </div>

            {/* Category Filter Pills */}
            <div className="mt-2.5 flex flex-wrap gap-1.5">
              {[
                ['', 'All Records'],
                ['products', 'Products'],
                ['customers', 'Customers'],
                ['suppliers', 'Suppliers'],
                ['sales_orders', 'Sales Orders'],
                ['purchase_orders', 'Purchase Orders'],
                ['employees', 'Employees'],
                ['projects', 'Projects'],
                ['leads', 'Leads'],
              ].map(([val, label]) => (
                <button
                  key={label}
                  onClick={() => setSearchCat(val)}
                  className={`rounded-full px-2.5 py-1 text-[11px] font-bold transition-colors ${
                    searchCat === val
                      ? 'bg-blue-600 text-white'
                      : 'bg-slate-100 text-slate-600 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300'
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>

            {recentSearches.length > 0 && cmdQuery.trim().length === 0 && (
              <div className="mt-3 flex flex-wrap items-center gap-1.5 text-xs">
                <span className="font-bold text-slate-400">Recent:</span>
                {recentSearches.map((r) => (
                  <button
                    key={r}
                    onClick={() => setCmdQuery(r)}
                    className="rounded-lg bg-slate-100 px-2 py-0.5 font-semibold text-slate-600 hover:bg-blue-50 hover:text-blue-700 dark:bg-slate-800 dark:text-slate-300"
                  >
                    {r}
                  </button>
                ))}
              </div>
            )}

            <div className="mt-3 max-h-80 space-y-1 overflow-y-auto">
              {cmdQuery.trim().length >= 2 && (
                <div className="mb-2">
                  <div className="px-2 py-1 text-[10px] font-extrabold uppercase tracking-wider text-slate-400">
                    {searching ? 'Searching MySQL records...' : `Live Business Records (${liveHits.length})`}
                  </div>
                  {!searching && liveHits.length === 0 && (
                    <div className="px-3 py-2 text-xs text-slate-500">
                      No matching authorised records found for "{cmdQuery}".
                    </div>
                  )}
                  {liveHits.map((hit) => (
                    <button
                      key={`${hit.category}-${hit.id}`}
                      onClick={() => selectResult(hit.path, cmdQuery)}
                      className="flex w-full items-center justify-between rounded-xl px-3 py-2 text-left hover:bg-blue-50 dark:hover:bg-slate-800"
                    >
                      <div>
                        <div className="text-sm font-bold text-slate-900 dark:text-white">{hit.title}</div>
                        <div className="text-xs text-slate-500">{hit.subtitle}</div>
                      </div>
                      <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-[10px] font-bold text-indigo-700">
                        {hit.category}
                      </span>
                    </button>
                  ))}
                </div>
              )}

              <div className="px-2 py-1 text-[10px] font-extrabold uppercase tracking-wider text-slate-400">
                Modules & Quick Actions
              </div>
              {filteredNavItems.map((item) => (
                <button
                  key={`${item.tag}-${item.label}`}
                  onClick={() => selectResult(item.path)}
                  className="flex w-full items-center justify-between rounded-xl px-3 py-2 text-left text-sm font-semibold text-slate-700 hover:bg-blue-50 hover:text-blue-700 dark:text-slate-200 dark:hover:bg-slate-800"
                >
                  <span>{item.label}</span>
                  <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-bold text-slate-500 dark:bg-slate-800">
                    {item.tag}
                  </span>
                </button>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
