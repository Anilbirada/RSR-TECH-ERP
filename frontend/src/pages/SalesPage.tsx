import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { CheckCircle, DollarSign, FileText, ShoppingCart, Wallet } from 'lucide-react';
import { apiFetch } from '../lib/api';
import { useAuthStore } from '../store/authStore';

export const SalesPage: React.FC = () => {
  const [tab, setTab] = useState<'orders' | 'invoices'>('orders');
  const { accessToken, activeCompanyId } = useAuthStore();
  const qc = useQueryClient();
  const enabled = !!accessToken && !!activeCompanyId;

  const dashQ = useQuery({
    queryKey: ['sales', 'dashboard', activeCompanyId],
    queryFn: () =>
      apiFetch<{ open_sales_orders: number; total_invoiced: string; accounts_receivable: string; invoice_count: number }>(
        '/api/v1/sales/dashboard',
        { token: accessToken, companyId: activeCompanyId }
      ),
    enabled,
  });

  const ordersQ = useQuery({
    queryKey: ['sales', 'orders', activeCompanyId],
    queryFn: () =>
      apiFetch<Array<{ id: number; order_number: string; order_date: string; qty_ordered: string; qty_delivered: string; grand_total: string; status: string }>>(
        '/api/v1/sales/orders',
        { token: accessToken, companyId: activeCompanyId }
      ),
    enabled,
  });

  const invoicesQ = useQuery({
    queryKey: ['sales', 'invoices', activeCompanyId],
    queryFn: () =>
      apiFetch<Array<{ id: number; invoice_number: string; invoice_date: string; due_date: string; grand_total: string; paid_amount: string; outstanding: string; status: string }>>(
        '/api/v1/sales/invoices',
        { token: accessToken, companyId: activeCompanyId }
      ),
    enabled,
  });

  const confirmOrder = useMutation({
    mutationFn: (id: number) =>
      apiFetch(`/api/v1/sales/orders/${id}/confirm`, { method: 'POST', token: accessToken, companyId: activeCompanyId }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['sales'] }),
  });

  const postInvoice = useMutation({
    mutationFn: (id: number) =>
      apiFetch(`/api/v1/sales/invoices/${id}/post`, { method: 'POST', token: accessToken, companyId: activeCompanyId }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['sales'] }),
  });

  const d = dashQ.data?.data;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
          Sales Management (Order-to-Cash)
        </h1>
        <p className="mt-1 text-sm font-medium text-slate-500">
          Sales orders with credit-limit checks & stock reservations, deliveries with COGS GL, customer invoices, and AR receipts.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: 'Open Sales Orders', val: d?.open_sales_orders ?? 0, grad: 'from-blue-600 to-indigo-600', icon: ShoppingCart },
          { label: 'Total Invoiced', val: d?.total_invoiced ?? '0.0000', grad: 'from-emerald-600 to-teal-500', icon: DollarSign },
          { label: 'Accounts Receivable', val: d?.accounts_receivable ?? '0.0000', grad: 'from-amber-500 to-orange-500', icon: Wallet },
          { label: 'Posted Invoices', val: d?.invoice_count ?? 0, grad: 'from-violet-600 to-purple-500', icon: FileText },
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
        {(['orders', 'invoices'] as const).map((k) => (
          <button
            key={k}
            onClick={() => setTab(k)}
            className={`border-b-2 px-4 py-3 text-sm font-bold capitalize ${
              tab === k ? 'border-blue-600 text-blue-600' : 'border-transparent text-slate-500'
            }`}
          >
            {k === 'orders' ? 'Sales Orders' : 'Customer Invoices'}
          </button>
        ))}
      </div>

      {tab === 'orders' && (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
              <tr>
                <th className="px-5 py-3.5">Order #</th>
                <th className="px-5 py-3.5">Date</th>
                <th className="px-5 py-3.5 text-right">Delivered / Ordered</th>
                <th className="px-5 py-3.5 text-right">Grand Total</th>
                <th className="px-5 py-3.5">Status</th>
                <th className="px-5 py-3.5">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(ordersQ.data?.data ?? []).map((o) => (
                <tr key={o.id}>
                  <td className="px-5 py-3 font-mono font-bold text-blue-600">{o.order_number}</td>
                  <td className="px-5 py-3 font-mono text-xs">{o.order_date}</td>
                  <td className="px-5 py-3 text-right font-mono tabular-nums">{o.qty_delivered} / {o.qty_ordered}</td>
                  <td className="px-5 py-3 text-right font-mono font-bold tabular-nums">{o.grand_total}</td>
                  <td className="px-5 py-3"><span className="rounded-full bg-indigo-50 px-2.5 py-1 text-xs font-bold text-indigo-700">{o.status}</span></td>
                  <td className="px-5 py-3">
                    {o.status === 'DRAFT' && (
                      <button onClick={() => confirmOrder.mutate(o.id)} className="inline-flex items-center gap-1 rounded-lg bg-emerald-50 px-2.5 py-1 text-xs font-bold text-emerald-700">
                        <CheckCircle className="h-3.5 w-3.5" /> Confirm & Reserve
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'invoices' && (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
              <tr>
                <th className="px-5 py-3.5">Invoice #</th>
                <th className="px-5 py-3.5">Due Date</th>
                <th className="px-5 py-3.5 text-right">Total</th>
                <th className="px-5 py-3.5 text-right">Outstanding</th>
                <th className="px-5 py-3.5">Status</th>
                <th className="px-5 py-3.5">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(invoicesQ.data?.data ?? []).map((i) => (
                <tr key={i.id}>
                  <td className="px-5 py-3 font-mono font-bold text-blue-600">{i.invoice_number}</td>
                  <td className="px-5 py-3 font-mono text-xs">{i.due_date}</td>
                  <td className="px-5 py-3 text-right font-mono tabular-nums">{i.grand_total}</td>
                  <td className="px-5 py-3 text-right font-mono font-bold tabular-nums">{i.outstanding}</td>
                  <td className="px-5 py-3"><span className="rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-bold text-emerald-700">{i.status}</span></td>
                  <td className="px-5 py-3">
                    {i.status === 'DRAFT' && (
                      <button onClick={() => postInvoice.mutate(i.id)} className="rounded-lg bg-blue-50 px-2.5 py-1 text-xs font-bold text-blue-700">
                        Post to AR & GL
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
