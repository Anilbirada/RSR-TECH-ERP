import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { CalendarCheck, CheckCircle, Clock, Plus, UserCheck, Users, Wallet } from 'lucide-react';
import { apiFetch } from '../lib/api';
import { useAuthStore } from '../store/authStore';

export const HrPayrollPage: React.FC = () => {
  const [tab, setTab] = useState<'employees' | 'attendance' | 'leaves' | 'payroll'>('employees');
  const [empCode, setEmpCode] = useState('');
  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [email, setEmail] = useState('');
  const [salary, setSalary] = useState('');
  const [payMonth, setPayMonth] = useState(new Date().toISOString().slice(0, 7));

  const { accessToken, activeCompanyId } = useAuthStore();
  const qc = useQueryClient();
  const enabled = !!accessToken && !!activeCompanyId;

  const dashQ = useQuery({
    queryKey: ['hr', 'dashboard', activeCompanyId],
    queryFn: () =>
      apiFetch<{
        total_employees: number;
        present_today: number;
        absent_today: number;
        late_arrivals: number;
        pending_leave_approvals: number;
        latest_payroll_status: string;
      }>('/api/v1/hr/dashboard', { token: accessToken, companyId: activeCompanyId }),
    enabled,
  });

  const empsQ = useQuery({
    queryKey: ['hr', 'employees', activeCompanyId],
    queryFn: () =>
      apiFetch<Array<{ id: number; employee_code: string; full_name: string; email: string; designation?: string; base_salary: string; employment_status: string }>>(
        '/api/v1/hr/employees',
        { token: accessToken, companyId: activeCompanyId }
      ),
    enabled,
  });

  const attQ = useQuery({
    queryKey: ['hr', 'attendance', activeCompanyId],
    queryFn: () =>
      apiFetch<Array<{ id: number; employee_id: number; attendance_date: string; work_mode: string; status: string; overtime_mins: number }>>(
        '/api/v1/hr/attendance',
        { token: accessToken, companyId: activeCompanyId }
      ),
    enabled,
  });

  const leavesQ = useQuery({
    queryKey: ['hr', 'leaves', activeCompanyId],
    queryFn: () =>
      apiFetch<Array<{ id: number; employee_id: number; leave_type_code: string; start_date: string; end_date: string; total_days: string; status: string }>>(
        '/api/v1/hr/leaves',
        { token: accessToken, companyId: activeCompanyId }
      ),
    enabled,
  });

  const payrollQ = useQuery({
    queryKey: ['hr', 'payroll', activeCompanyId],
    queryFn: () =>
      apiFetch<Array<{ id: number; payroll_month: string; total_gross: string; total_deductions: string; total_net: string; status: string }>>(
        '/api/v1/hr/payroll-runs',
        { token: accessToken, companyId: activeCompanyId }
      ),
    enabled,
  });

  const createEmp = useMutation({
    mutationFn: () =>
      apiFetch('/api/v1/hr/employees', {
        method: 'POST',
        token: accessToken,
        companyId: activeCompanyId,
        body: JSON.stringify({
          employee_code: empCode,
          first_name: firstName,
          last_name: lastName,
          email,
          date_of_joining: new Date().toISOString().slice(0, 10),
          base_salary: salary,
        }),
      }),
    onSuccess: () => {
      setEmpCode('');
      setFirstName('');
      setLastName('');
      setEmail('');
      setSalary('');
      qc.invalidateQueries({ queryKey: ['hr'] });
    },
  });

  const approveLeave = useMutation({
    mutationFn: (id: number) =>
      apiFetch(`/api/v1/hr/leaves/${id}/approve`, { method: 'POST', token: accessToken, companyId: activeCompanyId }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['hr'] }),
  });

  const preparePayroll = useMutation({
    mutationFn: () =>
      apiFetch('/api/v1/hr/payroll-runs/prepare', {
        method: 'POST',
        token: accessToken,
        companyId: activeCompanyId,
        body: JSON.stringify({ payroll_month: payMonth }),
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['hr'] }),
  });

  const postPayroll = useMutation({
    mutationFn: (id: number) =>
      apiFetch(`/api/v1/hr/payroll-runs/${id}/post`, {
        method: 'POST',
        token: accessToken,
        companyId: activeCompanyId,
        body: JSON.stringify({ posting_date: new Date().toISOString().slice(0, 10) }),
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['hr'] }),
  });

  const d = dashQ.data?.data;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
          HR & Payroll Management
        </h1>
        <p className="mt-1 text-sm font-medium text-slate-500">
          Employee lifecycle, real-time attendance & overtime, leave approvals, and payroll runs integrated with Finance GL.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: 'Active Employees', val: d?.total_employees ?? 0, grad: 'from-blue-600 to-indigo-600', icon: Users },
          { label: 'Present Today', val: d?.present_today ?? 0, grad: 'from-emerald-600 to-teal-500', icon: UserCheck },
          { label: 'Pending Leave Approvals', val: d?.pending_leave_approvals ?? 0, grad: 'from-amber-500 to-orange-500', icon: CalendarCheck },
          { label: 'Latest Payroll Status', val: d?.latest_payroll_status ?? 'NOT_RUN', grad: 'from-violet-600 to-purple-500', icon: Wallet },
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
            ['employees', 'Employees'],
            ['attendance', 'Attendance Logs'],
            ['leaves', 'Leave Approvals'],
            ['payroll', 'Payroll Runs'],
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

      {tab === 'employees' && (
        <div className="space-y-4">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              createEmp.mutate();
            }}
            className="grid gap-3 rounded-2xl border border-slate-200 bg-slate-50/70 p-4 md:grid-cols-6 dark:border-slate-800 dark:bg-slate-900"
          >
            <input required placeholder="Code (EMP-01)" value={empCode} onChange={(e) => setEmpCode(e.target.value)} className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold dark:border-slate-700 dark:bg-slate-800" />
            <input required placeholder="First Name" value={firstName} onChange={(e) => setFirstName(e.target.value)} className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold dark:border-slate-700 dark:bg-slate-800" />
            <input required placeholder="Last Name" value={lastName} onChange={(e) => setLastName(e.target.value)} className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold dark:border-slate-700 dark:bg-slate-800" />
            <input required type="email" placeholder="Work Email" value={email} onChange={(e) => setEmail(e.target.value)} className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold dark:border-slate-700 dark:bg-slate-800" />
            <input required type="number" step="0.01" placeholder="Base Salary" value={salary} onChange={(e) => setSalary(e.target.value)} className="rounded-xl border border-slate-300 bg-white px-3 py-2 font-mono text-sm font-semibold dark:border-slate-700 dark:bg-slate-800" />
            <button type="submit" className="flex items-center justify-center gap-1.5 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 px-4 py-2 text-sm font-bold text-white">
              <Plus className="h-4 w-4" /> Register
            </button>
          </form>

          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
                <tr>
                  <th className="px-5 py-3.5">Code</th>
                  <th className="px-5 py-3.5">Employee</th>
                  <th className="px-5 py-3.5">Email</th>
                  <th className="px-5 py-3.5 text-right">Base Salary</th>
                  <th className="px-5 py-3.5">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {(empsQ.data?.data ?? []).map((e) => (
                  <tr key={e.id}>
                    <td className="px-5 py-3 font-mono font-bold text-blue-600">{e.employee_code}</td>
                    <td className="px-5 py-3 font-semibold">{e.full_name}</td>
                    <td className="px-5 py-3 font-mono text-xs">{e.email}</td>
                    <td className="px-5 py-3 text-right font-mono tabular-nums">{e.base_salary}</td>
                    <td className="px-5 py-3"><span className="rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-bold text-emerald-700">{e.employment_status}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'attendance' && (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
              <tr>
                <th className="px-5 py-3.5">Date</th>
                <th className="px-5 py-3.5">Employee ID</th>
                <th className="px-5 py-3.5">Mode</th>
                <th className="px-5 py-3.5">Status</th>
                <th className="px-5 py-3.5 text-right">Overtime (mins)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(attQ.data?.data ?? []).map((a) => (
                <tr key={a.id}>
                  <td className="px-5 py-3 font-mono text-xs">{a.attendance_date}</td>
                  <td className="px-5 py-3 font-mono">#{a.employee_id}</td>
                  <td className="px-5 py-3 text-xs font-bold">{a.work_mode}</td>
                  <td className="px-5 py-3 text-xs font-bold text-emerald-600">{a.status}</td>
                  <td className="px-5 py-3 text-right font-mono tabular-nums"><Clock className="mr-1 inline h-3.5 w-3.5" />{a.overtime_mins}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'leaves' && (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
              <tr>
                <th className="px-5 py-3.5">Employee</th>
                <th className="px-5 py-3.5">Type</th>
                <th className="px-5 py-3.5">Dates</th>
                <th className="px-5 py-3.5 text-right">Days</th>
                <th className="px-5 py-3.5">Status</th>
                <th className="px-5 py-3.5">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(leavesQ.data?.data ?? []).map((l) => (
                <tr key={l.id}>
                  <td className="px-5 py-3 font-mono">#{l.employee_id}</td>
                  <td className="px-5 py-3 font-bold">{l.leave_type_code}</td>
                  <td className="px-5 py-3 font-mono text-xs">{l.start_date} → {l.end_date}</td>
                  <td className="px-5 py-3 text-right font-mono tabular-nums">{l.total_days}</td>
                  <td className="px-5 py-3 text-xs font-bold">{l.status}</td>
                  <td className="px-5 py-3">
                    {l.status === 'PENDING' && (
                      <button onClick={() => approveLeave.mutate(l.id)} className="inline-flex items-center gap-1 rounded-lg bg-emerald-50 px-2.5 py-1 text-xs font-bold text-emerald-700">
                        <CheckCircle className="h-3.5 w-3.5" /> Approve
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'payroll' && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center gap-3 rounded-2xl border border-slate-200 bg-slate-50/70 p-4 dark:border-slate-800 dark:bg-slate-900">
            <input type="month" value={payMonth} onChange={(e) => setPayMonth(e.target.value)} className="rounded-xl border border-slate-300 bg-white px-3 py-2 font-mono text-sm font-bold dark:border-slate-700 dark:bg-slate-800" />
            <button onClick={() => preparePayroll.mutate()} className="rounded-xl bg-gradient-to-r from-violet-600 to-indigo-600 px-4 py-2 text-sm font-extrabold text-white">
              Prepare Monthly Payroll Run
            </button>
          </div>
          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
                <tr>
                  <th className="px-5 py-3.5">Month</th>
                  <th className="px-5 py-3.5 text-right">Total Gross</th>
                  <th className="px-5 py-3.5 text-right">Deductions</th>
                  <th className="px-5 py-3.5 text-right">Total Net</th>
                  <th className="px-5 py-3.5">Status</th>
                  <th className="px-5 py-3.5">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {(payrollQ.data?.data ?? []).map((r) => (
                  <tr key={r.id}>
                    <td className="px-5 py-3 font-mono font-bold text-violet-600">{r.payroll_month}</td>
                    <td className="px-5 py-3 text-right font-mono tabular-nums">{r.total_gross}</td>
                    <td className="px-5 py-3 text-right font-mono tabular-nums">{r.total_deductions}</td>
                    <td className="px-5 py-3 text-right font-mono font-bold tabular-nums">{r.total_net}</td>
                    <td className="px-5 py-3"><span className="rounded-full bg-indigo-50 px-2.5 py-1 text-xs font-bold text-indigo-700">{r.status}</span></td>
                    <td className="px-5 py-3">
                      {r.status === 'DRAFT' && (
                        <button onClick={() => postPayroll.mutate(r.id)} className="rounded-lg bg-emerald-50 px-2.5 py-1 text-xs font-bold text-emerald-700">
                          Approve & Post to GL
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
    </div>
  );
};
