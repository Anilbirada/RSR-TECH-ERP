import { create } from 'zustand';

export interface CompanySummary {
  id: number;
  code: string;
  legal_name: string;
  trade_name?: string | null;
  base_currency: string;
}

interface AuthState {
  realm: 'tenant' | 'platform' | null;
  accessToken: string | null;
  refreshToken: string | null;
  tenantSlug: string | null;
  tenantName: string | null;
  userEmail: string | null;
  userName: string | null;
  activeCompanyId: number | null;
  companies: CompanySummary[];
  darkMode: boolean;
  setTenantSession: (payload: {
    accessToken: string;
    refreshToken: string;
    tenantSlug: string;
    tenantName: string;
    userEmail: string;
    userName: string;
    defaultCompanyId: number | null;
  }) => void;
  setPlatformSession: (payload: { accessToken: string; email: string; fullName: string }) => void;
  setCompanies: (companies: CompanySummary[], activeCompanyId: number | null) => void;
  switchCompany: (companyId: number) => void;
  toggleDarkMode: () => void;
  logout: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  realm: null,
  accessToken: null,
  refreshToken: null,
  tenantSlug: null,
  tenantName: null,
  userEmail: null,
  userName: null,
  activeCompanyId: null,
  companies: [],
  darkMode: false,

  setTenantSession: (p) =>
    set({
      realm: 'tenant',
      accessToken: p.accessToken,
      refreshToken: p.refreshToken,
      tenantSlug: p.tenantSlug,
      tenantName: p.tenantName,
      userEmail: p.userEmail,
      userName: p.userName,
      activeCompanyId: p.defaultCompanyId,
    }),

  setPlatformSession: (p) =>
    set({
      realm: 'platform',
      accessToken: p.accessToken,
      refreshToken: null,
      tenantSlug: null,
      tenantName: 'Platform Console',
      userEmail: p.email,
      userName: p.fullName,
      activeCompanyId: null,
      companies: [],
    }),

  setCompanies: (companies, activeCompanyId) =>
    set((s) => ({
      companies,
      activeCompanyId: activeCompanyId ?? s.activeCompanyId ?? (companies[0]?.id ?? null),
    })),

  switchCompany: (companyId) => set({ activeCompanyId: companyId }),

  toggleDarkMode: () =>
    set((s) => {
      const next = !s.darkMode;
      document.documentElement.classList.toggle('dark', next);
      return { darkMode: next };
    }),

  logout: () =>
    set({
      realm: null,
      accessToken: null,
      refreshToken: null,
      tenantSlug: null,
      tenantName: null,
      userEmail: null,
      userName: null,
      activeCompanyId: null,
      companies: [],
    }),
}));
