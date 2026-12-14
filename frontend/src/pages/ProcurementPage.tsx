import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { CheckCircle, ClipboardCheck, FileSpreadsheet, Plus, Truck, Users } from 'lucide-react';
import { apiFetch } from '../lib/api';
import { useAuthStore } from '../store/authStore';

export const ProcurementPage: React.FC = () => {
  const [tab, setTab] = useState<'suppliers' | 'pos' | 'grns' | 'bills'>('suppliers');
  const [supCode, setSupCode] = useState('');
  const [supName, setSupName] = useState('');
  const [gstin, setGstin] = useState('');
  const { accessToken, activeCompanyId } = useAuthStore();
  const qc = useQueryClient();
  const enabled = !!accessToken && !!activeCompanyId;

  const dashQ = useQuery({
    queryKey: ['procurement', 'dashboard', activeCompanyId],
    queryFn: () =>
      apiFetch<{ total_suppliers: number; active_suppliers: number; open_purchase_orders: number; pending_grns: number; outstanding_payables: string }>(
        '/api/v1/procurement/dashboard',
        { token: accessToken, companyId: activeCompanyId }
      ),
    enabled,
  });

  const suppliersQ = useQuery({
    queryKey: ['procurement', 'suppliers', activeCompanyId],
    queryFn: () =>
      apiFetch<Array<{ id: number; supplier_code: string; company_name: string; gstin_tax_id?: string; payment_terms: number; status: string }>>(
        '/api/v1/procurement/suppliers',
        { token: accessToken, companyId: activeCompanyId }
      ),
    enabled,
  });

  const posQ = useQuery({
    queryKey: ['procurement', 'pos', activeCompanyId],
    queryFn: () =>
      apiFetch<Array<{ id: number; po_number: string; order_date: string; qty_ordered: string; qty_received: string; grand_total: string; status: string }>>(
        '/api/v1/procurement/purchase-orders',
        { token: accessToken, companyId: activeCompanyId }
      ),
    enabled,
  });

  const grnsQ = useQuery({
    queryKey: ['procurement', 'grns', activeCompanyId],
    queryFn: () =>
      apiFetch<Array<{ id: number; grn_number: string; received_date: string; qty_received: string; qc_status: string; status: string }>>(
        '/api/v1/procurement/grns',
        { token: accessToken, companyId: activeCompanyId }
      ),
    enabled,
  });

  const billsQ = useQuery({
    queryKey: ['procurement', 'bills', activeCompanyId],
    queryFn: () =>
      apiFetch<Array<{ id: number; bill_number: string; bill_date: string; grand_total: string; three_way_match: string; status: string }>>(
        '/api/v1/procurement/vendor-invoices',
        { token: accessToken, companyId: activeCompanyId }
      ),
    enabled,
  });

  const createSup = useMutation({
    mutationFn: () =>
      apiFetch('/api/v1/procurement/suppliers', {
        method: 'POST',
        token: accessToken,
        companyId: activeCompanyId,
        body: JSON.stringify({ supplier_code: supCode, company_name: supName, gstin_tax_id: gstin || undefined }),
      }),
    onSuccess: () => {
      setSupCode('');
      setSupName('');
      setGstin('');
      qc.invalidateQueries({ queryKey: ['procurement'] });
    },
  });

  const approvePo = useMutation({
    mutationFn: (id: number) =>
      apiFetch(`/api/v1/procurement/purchase-orders/${id}/approve`, { method: 'POST', token: accessToken, companyId: activeCompanyId }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['procurement'] }),
  });

  const postGrn = useMutation({
    mutationFn: (id: number) =>
      apiFetch(`/api/v1/procurement/grns/${id}/post`, { method: 'POST', token: accessToken, companyId: activeCompanyId }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['procurement'] }),
  });

  const d = dashQ.data?.data;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
          Procurement & Purchase
        </h1>
        <p className="mt-1 text-sm font-medium text-slate-500">
          Supplier directory, Purchase Orders, Goods Receipt Notes, and automated Three-Way Matching (PO → GRN → Bill).
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: 'Active Suppliers', val: d?.active_suppliers ?? 0, grad: 'from-blue-600 to-indigo-600', icon: Users },
          { label: 'Open Purchase Orders', val: d?.open_purchase_orders ?? 0, grad: 'from-violet-600 to-purple-500', icon: Truck },
          { label: 'Pending GRNs', val: d?.pending_grns ?? 0, grad: 'from-amber-500 to-orange-500', icon: ClipboardCheck },
          { label: 'Outstanding Payables', val: d?.outstanding_payables ?? '0.0000', grad: 'from-rose-600 to-pink-500', icon: FileSpreadsheet },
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
            ['suppliers', 'Suppliers'],
            ['pos', 'Purchase Orders'],
            ['grns', 'Goods Receipts (GRN)'],
            ['bills', 'Vendor Bills (3-Way Match)'],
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

      {tab === 'suppliers' && (
        <div className="space-y-4">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              createSup.mutate();
            }}
            className="flex flex-wrap gap-3 rounded-2xl border border-slate-200 bg-slate-50/70 p-4 dark:border-slate-800 dark:bg-slate-900"
          >
            <input required placeholder="Supplier Code" value={supCode} onChange={(e) => setSupCode(e.target.value)} className="w-40 rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold dark:border-slate-700 dark:bg-slate-800" />
            <input required placeholder="Company / Trade Name" value={supName} onChange={(e) => setSupName(e.target.value)} className="flex-1 rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold dark:border-slate-700 dark:bg-slate-800" />
            <input placeholder="GSTIN / Tax ID" value={gstin} onChange={(e) => setGstin(e.target.value)} className="w-48 rounded-xl border border-slate-300 bg-white px-3 py-2 font-mono text-sm font-semibold dark:border-slate-700 dark:bg-slate-800" />
            <button type="submit" className="flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 px-4 py-2 text-sm font-bold text-white">
              <Plus className="h-4 w-4" /> Register Supplier
            </button>
          </form>

          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
                <tr>
                  <th className="px-5 py-3.5">Code</th>
                  <th className="px-5 py-3.5">Company Name</th>
                  <th className="px-5 py-3.5">GSTIN / Tax ID</th>
                  <th className="px-5 py-3.5">Terms</th>
                  <th className="px-5 py-3.5">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {(suppliersQ.data?.data ?? []).map((s) => (
                  <tr key={s.id}>
                    <td className="px-5 py-3 font-mono font-bold text-blue-600">{s.supplier_code}</td>
                    <td className="px-5 py-3 font-semibold">{s.company_name}</td>
                    <td className="px-5 py-3 font-mono text-xs">{s.gstin_tax_id || '-'}</td>
                    <td className="px-5 py-3">Net {s.payment_terms}d</td>
                    <td className="px-5 py-3"><span className="rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-bold text-emerald-700">{s.status}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'pos' && (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
              <tr>
                <th className="px-5 py-3.5">PO #</th>
                <th className="px-5 py-3.5">Date</th>
                <th className="px-5 py-3.5 text-right">Ordered / Recv</th>
                <th className="px-5 py-3.5 text-right">Total</th>
                <th className="px-5 py-3.5">Status</th>
                <th className="px-5 py-3.5">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(posQ.data?.data ?? []).map((p) => (
                <tr key={p.id}>
                  <td className="px-5 py-3 font-mono font-bold text-blue-600">{p.po_number}</td>
                  <td className="px-5 py-3 font-mono text-xs">{p.order_date}</td>
                  <td className="px-5 py-3 text-right font-mono tabular-nums">{p.qty_received} / {p.qty_ordered}</td>
                  <td className="px-5 py-3 text-right font-mono font-bold tabular-nums">{p.grand_total}</td>
                  <td className="px-5 py-3"><span className="rounded-full bg-indigo-50 px-2.5 py-1 text-xs font-bold text-indigo-700">{p.status}</span></td>
                  <td className="px-5 py-3">
                    {p.status === 'DRAFT' && (
                      <button onClick={() => approvePo.mutate(p.id)} className="inline-flex items-center gap-1 rounded-lg bg-emerald-50 px-2.5 py-1 text-xs font-bold text-emerald-700">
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

      {tab === 'grns' && (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
              <tr>
                <th className="px-5 py-3.5">GRN #</th>
                <th className="px-5 py-3.5">Date</th>
                <th className="px-5 py-3.5 text-right">Qty Received</th>
                <th className="px-5 py-3.5">QC</th>
                <th className="px-5 py-3.5">Status</th>
                <th className="px-5 py-3.5">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(grnsQ.data?.data ?? []).map((g) => (
                <tr key={g.id}>
                  <td className="px-5 py-3 font-mono font-bold text-blue-600">{g.grn_number}</td>
                  <td className="px-5 py-3 font-mono text-xs">{g.received_date}</td>
                  <td className="px-5 py-3 text-right font-mono tabular-nums">{g.qty_received}</td>
                  <td className="px-5 py-3 text-xs font-bold">{g.qc_status}</td>
                  <td className="px-5 py-3 text-xs font-bold">{g.status}</td>
                  <td className="px-5 py-3">
                    {g.status === 'DRAFT' && (
                      <button onClick={() => postGrn.mutate(g.id)} className="rounded-lg bg-blue-50 px-2.5 py-1 text-xs font-bold text-blue-700">
                        Post to Stock & GL
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'bills' && (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
              <tr>
                <th className="px-5 py-3.5">Bill #</th>
                <th className="px-5 py-3.5">Date</th>
                <th className="px-5 py-3.5 text-right">Total</th>
                <th className="px-5 py-3.5">3-Way Match</th>
                <th className="px-5 py-3.5">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(billsQ.data?.data ?? []).map((b) => (
                <tr key={b.id}>
                  <td className="px-5 py-3 font-mono font-bold text-blue-600">{b.bill_number}</td>
                  <td className="px-5 py-3 font-mono text-xs">{b.bill_date}</td>
                  <td className="px-5 py-3 text-right font-mono font-bold tabular-nums">{b.grand_total}</td>
                  <td className="px-5 py-3">
                    <span className={`rounded-full px-2.5 py-1 text-xs font-bold ${b.three_way_match === 'MATCHED' ? 'bg-emerald-50 text-emerald-700' : 'bg-amber-50 text-amber-700'}`}>
                      {b.three_way_match}
                    </span>
                  </td>
                  <td className="px-5 py-3 text-xs font-bold">{b.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
