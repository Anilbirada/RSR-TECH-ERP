import React from 'react';
import { BrowserRouter, Navigate, Route, Routes, useParams } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { TenantShell } from './layouts/TenantShell';
import { AdminPage } from './pages/AdminPage';
import { CrmPage } from './pages/CrmPage';
import { ExecutiveDashboardPage } from './pages/ExecutiveDashboardPage';
import { FinancePage } from './pages/FinancePage';
import { HrPayrollPage } from './pages/HrPayrollPage';
import { ImportCentrePage } from './pages/ImportCentrePage';
import { IndustryTemplatesPage } from './pages/IndustryTemplatesPage';
import { InventoryPage } from './pages/InventoryPage';
import { LoginPage } from './pages/LoginPage';
import { ManufacturingPage } from './pages/ManufacturingPage';
import { ModulesLauncherPage } from './pages/ModulesLauncherPage';
import { OrganisationPage } from './pages/OrganisationPage';
import { PlatformConsolePage } from './pages/PlatformConsolePage';
import { ProcurementPage } from './pages/ProcurementPage';
import { ProjectsPage } from './pages/ProjectsPage';
import { SalesPage } from './pages/SalesPage';
import { TenantConsolePage } from './pages/TenantConsolePage';
import { WorkCentrePage } from './pages/WorkCentrePage';
import { WorkflowBuilderPage } from './pages/WorkflowBuilderPage';
import { useAuthStore } from './store/authStore';

const queryClient = new QueryClient();

const RoadmapModuleNotice: React.FC = () => {
  const { moduleId } = useParams();
  return (
    <div className="mx-auto max-w-2xl rounded-3xl border border-slate-200 bg-white p-8 shadow-sm dark:border-slate-800 dark:bg-slate-900">
      <div className="inline-flex rounded-full bg-blue-50 px-3 py-1 text-xs font-bold text-blue-700">
        Scheduled Module ({moduleId})
      </div>
      <h2 className="mt-3 font-display text-2xl font-extrabold text-slate-900 dark:text-white">
        Module Scheduled in 12-Month Enterprise Roadmap
      </h2>
      <p className="mt-2 text-sm font-medium text-slate-600 dark:text-slate-300">
        Per RSR TECH ERP governance rules, disconnected dummy screens and fabricated metrics are never rendered. This
        module activates once its MySQL 8.4 schema, backend services, RBAC policies, and automated QA suite are
        completed in its designated roadmap phase.
      </p>
    </div>
  );
};

const RequireTenantAuth: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { realm, accessToken } = useAuthStore();
  if (realm !== 'tenant' || !accessToken) return <Navigate to="/login" replace />;
  return <>{children}</>;
};

const RequirePlatformAuth: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { realm, accessToken } = useAuthStore();
  if (realm !== 'platform' || !accessToken) return <Navigate to="/login" replace />;
  return <>{children}</>;
};

export const App: React.FC = () => (
  <QueryClientProvider client={queryClient}>
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route
          path="/app"
          element={
            <RequireTenantAuth>
              <TenantShell />
            </RequireTenantAuth>
          }
        >
          <Route index element={<Navigate to="/app/modules" replace />} />
          <Route path="modules" element={<ModulesLauncherPage />} />
          <Route path="dashboard" element={<ExecutiveDashboardPage />} />
          <Route path="work-centre" element={<WorkCentrePage />} />
          <Route path="workflows" element={<WorkflowBuilderPage />} />
          <Route path="industry-templates" element={<IndustryTemplatesPage />} />
          <Route path="import-centre" element={<ImportCentrePage />} />
          <Route path="tenant-console" element={<TenantConsolePage />} />
          <Route path="organisation" element={<OrganisationPage />} />
          <Route path="finance" element={<FinancePage />} />
          <Route path="inventory" element={<InventoryPage />} />
          <Route path="procurement" element={<ProcurementPage />} />
          <Route path="sales" element={<SalesPage />} />
          <Route path="crm" element={<CrmPage />} />
          <Route path="hr" element={<HrPayrollPage />} />
          <Route path="manufacturing" element={<ManufacturingPage />} />
          <Route path="projects" element={<ProjectsPage />} />
          <Route path="admin" element={<AdminPage />} />
          <Route path="roadmap/:moduleId" element={<RoadmapModuleNotice />} />
        </Route>
        <Route
          path="/platform"
          element={
            <RequirePlatformAuth>
              <PlatformConsolePage />
            </RequirePlatformAuth>
          }
        />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    </BrowserRouter>
  </QueryClientProvider>
);
export default App;
