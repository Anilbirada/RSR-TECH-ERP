import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { AlertOctagon, CheckCircle2, Factory, Gauge, Play, Wrench } from 'lucide-react';
import { apiFetch } from '../lib/api';
import { useAuthStore } from '../store/authStore';

export const ManufacturingPage: React.FC = () => {
  const [tab, setTab] = useState<'orders' | 'exceptions' | 'boms' | 'workcentres'>('orders');
  const { accessToken, activeCompanyId } = useAuthStore();
  const qc = useQueryClient();
  const enabled = !!accessToken && !!activeCompanyId;

  const dashQ = useQuery({
    queryKey: ['mfg', 'dashboard', activeCompanyId],
    queryFn: () =>
      apiFetch<{
        active_orders: number;
        in_progress: number;
        material_blocked: number;
        completed_orders: number;
        overdue_orders: number;
        production_yield_pct: string;
        open_exceptions: number;
      }>('/api/v1/manufacturing/dashboard', { token: accessToken, companyId: activeCompanyId }),
    enabled,
  });

  const ordersQ = useQuery({
    queryKey: ['mfg', 'orders', activeCompanyId],
    queryFn: () =>
      apiFetch<Array<{ id: number; order_number: string; planned_qty: string; produced_qty: string; scrap_qty: string; planned_end: string; status: string }>>(
        '/api/v1/manufacturing/orders',
        { token: accessToken, companyId: activeCompanyId }
      ),
    enabled,
  });

  const excQ = useQuery({
    queryKey: ['mfg', 'exceptions', activeCompanyId],
    queryFn: () =>
      apiFetch<Array<{ id: number; severity: string; category: string; title: string; status: string }>>(
        '/api/v1/manufacturing/exceptions',
        { token: accessToken, companyId: activeCompanyId }
      ),
    enabled,
  });

  const bomsQ = useQuery({
    queryKey: ['mfg', 'boms', activeCompanyId],
    queryFn: () =>
      apiFetch<Array<{ id: number; bom_code: string; finished_product_id: number; output_qty: string }>>(
        '/api/v1/manufacturing/boms',
        { token: accessToken, companyId: activeCompanyId }
      ),
    enabled,
  });

  const wcQ = useQuery({
    queryKey: ['mfg', 'workcentres', activeCompanyId],
    queryFn: () =>
      apiFetch<Array<{ id: number; code: string; name: string; hourly_cost_rate: string; capacity_per_day: string }>>(
        '/api/v1/manufacturing/work-centres',
        { token: accessToken, companyId: activeCompanyId }
      ),
    enabled,
  });

  const releaseOrder = useMutation({
    mutationFn: (id: number) =>
      apiFetch(`/api/v1/manufacturing/orders/${id}/release`, { method: 'POST', token: accessToken, companyId: activeCompanyId }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['mfg'] }),
  });

  const resolveExc = useMutation({
    mutationFn: (id: number) =>
      apiFetch(`/api/v1/manufacturing/exceptions/${id}/resolve`, { method: 'POST', token: accessToken, companyId: activeCompanyId }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['mfg'] }),
  });

  const d = dashQ.data?.data;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
          Manufacturing & Production
        </h1>
        <p className="mt-1 text-sm font-medium text-slate-500">
          Multi-level BOMs, MRP shortage checks, shop-floor execution, yield tracking, and operational Action Center.
        </p>
      </div>

      {/* 8-Stage MFG FLOW Process Stepper */}
      <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs dark:border-slate-800 dark:bg-slate-900">
        <div className="mb-3 flex items-center justify-between">
          <span className="rounded-full bg-indigo-50 px-2.5 py-1 text-[11px] font-extrabold uppercase tracking-wider text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
            MFG FLOW · 8-Stage Execution Pipeline
          </span>
          <span className="text-xs font-semibold text-slate-500">Click any stage to jump</span>
        </div>
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-4 lg:grid-cols-8">
          {(
            [
              ['1', 'Work Centers', 'workcentres'],
              ['2', 'Routings', 'workcentres'],
              ['3', 'BOMs', 'boms'],
              ['4', 'Production Orders', 'orders'],
              ['5', 'Schedules', 'orders'],
              ['6', 'Shop Floor (MES)', 'orders'],
              ['7', 'WIP Tracking', 'orders'],
              ['8', 'Quality / Action', 'exceptions'],
            ] as const
          ).map(([num, label, targetTab]) => {
            const active = tab === targetTab;
            return (
              <button
                key={num}
                onClick={() => setTab(targetTab)}
                className={`flex items-center gap-2 rounded-xl border px-3 py-2 text-left text-xs font-bold transition-all ${
                  active
                    ? 'border-blue-500 bg-blue-50 text-blue-700 dark:bg-blue-950/60 dark:text-blue-300'
                    : 'border-slate-200 bg-slate-50/70 text-slate-700 hover:border-blue-300 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-300'
                }`}
              >
                <span
                  className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-[10px] font-extrabold ${
                    active ? 'bg-blue-600 text-white' : 'bg-slate-200 text-slate-700 dark:bg-slate-800 dark:text-slate-300'
                  }`}
                >
                  {num}
                </span>
                <span className="truncate">{label}</span>
              </button>
            );
          })}
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: 'Active Orders', val: d?.active_orders ?? 0, grad: 'from-blue-600 to-indigo-600', icon: Factory },
          { label: 'Material Blocked', val: d?.material_blocked ?? 0, grad: 'from-amber-500 to-rose-500', icon: AlertOctagon },
          { label: 'Production Yield %', val: `${d?.production_yield_pct ?? '0.00'}%`, grad: 'from-emerald-600 to-teal-500', icon: Gauge },
          { label: 'Action Center Alerts', val: d?.open_exceptions ?? 0, grad: 'from-violet-600 to-purple-500', icon: Wrench },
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
            ['orders', 'Production Orders'],
            ['exceptions', 'Action Center'],
            ['boms', 'Bills of Material'],
            ['workcentres', 'Work Centres'],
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

      {tab === 'orders' && (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
              <tr>
                <th className="px-5 py-3.5">Order #</th>
                <th className="px-5 py-3.5 text-right">Planned</th>
                <th className="px-5 py-3.5 text-right">Produced</th>
                <th className="px-5 py-3.5">Target End</th>
                <th className="px-5 py-3.5">Status</th>
                <th className="px-5 py-3.5">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(ordersQ.data?.data ?? []).map((o) => (
                <tr key={o.id}>
                  <td className="px-5 py-3 font-mono font-bold text-blue-600">{o.order_number}</td>
                  <td className="px-5 py-3 text-right font-mono tabular-nums">{o.planned_qty}</td>
                  <td className="px-5 py-3 text-right font-mono tabular-nums">{o.produced_qty}</td>
                  <td className="px-5 py-3 font-mono text-xs">{o.planned_end}</td>
                  <td className="px-5 py-3"><span className="rounded-full bg-indigo-50 px-2.5 py-1 text-xs font-bold text-indigo-700">{o.status}</span></td>
                  <td className="px-5 py-3">
                    {(o.status === 'PLANNED' || o.status === 'MATERIAL_BLOCKED') && (
                      <button onClick={() => releaseOrder.mutate(o.id)} className="inline-flex items-center gap-1 rounded-lg bg-emerald-50 px-2.5 py-1 text-xs font-bold text-emerald-700">
                        <Play className="h-3.5 w-3.5" /> Release & Consume
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'exceptions' && (
        <div className="space-y-3">
          {(excQ.data?.data ?? []).map((e) => (
            <div key={e.id} className="flex items-center justify-between rounded-2xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
              <div>
                <span className="rounded-full bg-rose-50 px-2.5 py-0.5 text-xs font-extrabold text-rose-700">{e.severity}</span>
                <span className="ml-2 text-xs font-bold text-slate-500">{e.category}</span>
                <div className="mt-1 font-semibold">{e.title}</div>
              </div>
              {e.status !== 'RESOLVED' ? (
                <button onClick={() => resolveExc.mutate(e.id)} className="inline-flex items-center gap-1 rounded-xl bg-emerald-50 px-3 py-1.5 text-xs font-bold text-emerald-700">
                  <CheckCircle2 className="h-4 w-4" /> Mark Resolved
                </button>
              ) : (
                <span className="text-xs font-bold text-emerald-600">RESOLVED</span>
              )}
            </div>
          ))}
        </div>
      )}

      {tab === 'boms' && (
        <div className="grid gap-4 md:grid-cols-3">
          {(bomsQ.data?.data ?? []).map((b) => (
            <div key={b.id} className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <div className="font-mono text-xs font-bold text-blue-600">{b.bom_code}</div>
              <div className="mt-1 text-sm font-semibold">Finished Product #{b.finished_product_id}</div>
              <div className="mt-2 font-mono text-xs text-slate-500">Output Qty: {b.output_qty}</div>
            </div>
          ))}
        </div>
      )}

      {tab === 'workcentres' && (
        <div className="grid gap-4 md:grid-cols-3">
          {(wcQ.data?.data ?? []).map((w) => (
            <div key={w.id} className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <div className="font-mono text-xs font-bold text-violet-600">{w.code}</div>
              <div className="mt-1 font-display text-lg font-extrabold">{w.name}</div>
              <div className="mt-2 font-mono text-xs text-slate-500">Rate: {w.hourly_cost_rate}/hr | Cap: {w.capacity_per_day}h/day</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
