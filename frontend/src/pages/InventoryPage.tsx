import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { AlertTriangle, Boxes, Package, Plus, Warehouse as WarehouseIcon } from 'lucide-react';
import { apiFetch } from '../lib/api';
import { useAuthStore } from '../store/authStore';

export const InventoryPage: React.FC = () => {
  const [tab, setTab] = useState<'balances' | 'mrp' | 'products' | 'warehouses' | 'ledger'>('balances');
  const [whCode, setWhCode] = useState('');
  const [whName, setWhName] = useState('');
  const [sku, setSku] = useState('');
  const [prodName, setProdName] = useState('');
  const [prodType, setProdType] = useState<'GOODS' | 'SERVICE'>('GOODS');
  const [purchaseCost, setPurchaseCost] = useState('0.00');
  const [sellingPrice, setSellingPrice] = useState('0.00');
  const [reorderLevel, setReorderLevel] = useState('10');
  const [adjWhId, setAdjWhId] = useState('');
  const [adjProdId, setAdjProdId] = useState('');
  const [adjQty, setAdjQty] = useState('');
  const [adjCost, setAdjCost] = useState('0.00');
  const [invMsg, setInvMsg] = useState<string | null>(null);
  const { accessToken, activeCompanyId } = useAuthStore();
  const qc = useQueryClient();
  const enabled = !!accessToken && !!activeCompanyId;

  const dashQ = useQuery({
    queryKey: ['inventory', 'dashboard', activeCompanyId],
    queryFn: () =>
      apiFetch<{ total_products: number; total_warehouses: number; inventory_valuation: string; low_stock_items: number }>(
        '/api/v1/inventory/dashboard',
        { token: accessToken, companyId: activeCompanyId }
      ),
    enabled,
  });

  const balancesQ = useQuery({
    queryKey: ['inventory', 'balances', activeCompanyId],
    queryFn: () =>
      apiFetch<Array<{ id: number; warehouse_code: string; sku: string; product_name: string; qty_on_hand: string; qty_reserved: string; qty_available: string; avg_unit_cost: string; valuation: string; low_stock: boolean }>>(
        '/api/v1/inventory/stock-balances',
        { token: accessToken, companyId: activeCompanyId }
      ),
    enabled,
  });

  const productsQ = useQuery({
    queryKey: ['inventory', 'products', activeCompanyId],
    queryFn: () =>
      apiFetch<Array<{ id: number; sku: string; name: string; product_type: string; purchase_cost: string; selling_price: string; reorder_level: string }>>(
        '/api/v1/inventory/products',
        { token: accessToken, companyId: activeCompanyId }
      ),
    enabled,
  });

  const warehousesQ = useQuery({
    queryKey: ['inventory', 'warehouses', activeCompanyId],
    queryFn: () =>
      apiFetch<Array<{ id: number; code: string; name: string; is_default: boolean }>>('/api/v1/inventory/warehouses', {
        token: accessToken,
        companyId: activeCompanyId,
      }),
    enabled,
  });

  const ledgerQ = useQuery({
    queryKey: ['inventory', 'ledger', activeCompanyId],
    queryFn: () =>
      apiFetch<Array<{ id: number; movement_type: string; source_doc_type: string; qty_change: string; unit_cost: string; running_qty: string; posting_time: string }>>(
        '/api/v1/inventory/stock-ledger',
        { token: accessToken, companyId: activeCompanyId }
      ),
    enabled,
  });

  const mrpQ = useQuery({
    queryKey: ['inventory', 'mrp', activeCompanyId],
    queryFn: () =>
      apiFetch<
        Array<{
          product_id: number;
          sku: string;
          product_name: string;
          demanded_qty: string;
          reorder_level: string;
          available_qty: string;
          shortage_qty: string;
          status: string;
          source_refs: string[];
          warehouse_stock: string[];
        }>
      >('/api/v1/inventory/mrp-shortages', { token: accessToken, companyId: activeCompanyId }),
    enabled,
  });

  const createWh = useMutation({
    mutationFn: () =>
      apiFetch('/api/v1/inventory/warehouses', {
        method: 'POST',
        token: accessToken,
        companyId: activeCompanyId,
        body: JSON.stringify({ code: whCode, name: whName }),
      }),
    onSuccess: () => {
      setWhCode('');
      setWhName('');
      setInvMsg('Warehouse created in MySQL.');
      qc.invalidateQueries({ queryKey: ['inventory'] });
    },
  });

  const createProd = useMutation({
    mutationFn: () =>
      apiFetch('/api/v1/inventory/products', {
        method: 'POST',
        token: accessToken,
        companyId: activeCompanyId,
        body: JSON.stringify({
          sku: sku.trim(),
          name: prodName.trim(),
          product_type: prodType,
          purchase_cost: purchaseCost,
          selling_price: sellingPrice,
          reorder_level: reorderLevel,
        }),
      }),
    onSuccess: () => {
      setSku('');
      setProdName('');
      setInvMsg('Product saved to MySQL and available across Sales, Purchase & Manufacturing.');
      qc.invalidateQueries({ queryKey: ['inventory'] });
    },
    onError: (e: unknown) => setInvMsg(e instanceof Error ? e.message : 'Failed to create product.'),
  });

  const createAdj = useMutation({
    mutationFn: () =>
      apiFetch('/api/v1/inventory/stock-adjustments', {
        method: 'POST',
        token: accessToken,
        companyId: activeCompanyId,
        body: JSON.stringify({
          warehouse_id: Number(adjWhId),
          product_id: Number(adjProdId),
          qty_change: adjQty,
          unit_cost: adjCost,
        }),
      }),
    onSuccess: () => {
      setAdjQty('');
      setInvMsg('Stock adjustment posted to immutable Stock Ledger.');
      qc.invalidateQueries({ queryKey: ['inventory'] });
    },
    onError: (e: unknown) => setInvMsg(e instanceof Error ? e.message : 'Stock adjustment failed.'),
  });

  const d = dashQ.data?.data;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
          Inventory & Warehouse Management
        </h1>
        <p className="mt-1 text-sm font-medium text-slate-500">
          Multi-warehouse stock balances, weighted-average valuation, negative-stock guards, and immutable stock ledger.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: 'Total Products', val: d?.total_products ?? 0, grad: 'from-blue-600 to-indigo-600', icon: Package },
          { label: 'Warehouses', val: d?.total_warehouses ?? 0, grad: 'from-violet-600 to-purple-500', icon: WarehouseIcon },
          { label: 'Stock Valuation', val: d?.inventory_valuation ?? '0.0000', grad: 'from-emerald-600 to-teal-500', icon: Boxes },
          { label: 'Low-Stock Alerts', val: d?.low_stock_items ?? 0, grad: 'from-amber-500 to-rose-500', icon: AlertTriangle },
        ].map((card) => {
          const Icon = card.icon;
          return (
            <div key={card.label} className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
              <div className={`h-1.5 bg-gradient-to-r ${card.grad}`} />
              <div className="flex items-center justify-between p-5">
                <div>
                  <div className="text-xs font-bold uppercase tracking-wider text-slate-500">{card.label}</div>
                  <div className="mt-2 font-mono text-2xl font-extrabold tabular-nums text-slate-900 dark:text-white">{card.val}</div>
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
            ['balances', 'Stock Balances'],
            ['mrp', 'MRP & Shortage Analysis'],
            ['products', 'Products'],
            ['warehouses', 'Warehouses'],
            ['ledger', 'Stock Ledger'],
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

      {invMsg && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-bold text-emerald-800">
          {invMsg}
        </div>
      )}

      {tab === 'balances' && (
        <div className="space-y-4">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (!adjWhId || !adjProdId || !adjQty) return;
              createAdj.mutate();
            }}
            className="flex flex-wrap gap-3 rounded-2xl border border-slate-200 bg-slate-50/70 p-4 dark:border-slate-800 dark:bg-slate-900"
          >
            <select
              required
              value={adjWhId}
              onChange={(e) => setAdjWhId(e.target.value)}
              className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold dark:border-slate-700 dark:bg-slate-800"
            >
              <option value="">Select Warehouse *</option>
              {(warehousesQ.data?.data ?? []).map((w) => (
                <option key={w.id} value={w.id}>
                  {w.code} — {w.name}
                </option>
              ))}
            </select>
            <select
              required
              value={adjProdId}
              onChange={(e) => setAdjProdId(e.target.value)}
              className="flex-1 rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold dark:border-slate-700 dark:bg-slate-800"
            >
              <option value="">Select Product *</option>
              {(productsQ.data?.data ?? []).map((p) => (
                <option key={p.id} value={p.id}>
                  {p.sku} — {p.name}
                </option>
              ))}
            </select>
            <input
              required
              type="number"
              step="0.01"
              placeholder="Qty (+/-) *"
              value={adjQty}
              onChange={(e) => setAdjQty(e.target.value)}
              className="w-32 rounded-xl border border-slate-300 bg-white px-3 py-2 font-mono text-sm font-semibold dark:border-slate-700 dark:bg-slate-800"
            />
            <input
              required
              type="number"
              step="0.01"
              placeholder="Unit Cost"
              value={adjCost}
              onChange={(e) => setAdjCost(e.target.value)}
              className="w-32 rounded-xl border border-slate-300 bg-white px-3 py-2 font-mono text-sm font-semibold dark:border-slate-700 dark:bg-slate-800"
            />
            <button
              type="submit"
              disabled={createAdj.isPending}
              className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 px-4 py-2 text-sm font-bold text-white"
            >
              <Plus className="h-4 w-4" /> Post Adjustment
            </button>
          </form>
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
              <tr>
                <th className="px-5 py-3.5">Warehouse</th>
                <th className="px-5 py-3.5">SKU</th>
                <th className="px-5 py-3.5">Product</th>
                <th className="px-5 py-3.5 text-right">On Hand</th>
                <th className="px-5 py-3.5 text-right">Available</th>
                <th className="px-5 py-3.5 text-right">Valuation</th>
                <th className="px-5 py-3.5">Alert</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(balancesQ.data?.data ?? []).map((b) => (
                <tr key={b.id}>
                  <td className="px-5 py-3 font-mono font-bold text-indigo-600">{b.warehouse_code}</td>
                  <td className="px-5 py-3 font-mono font-bold">{b.sku}</td>
                  <td className="px-5 py-3 font-semibold">{b.product_name}</td>
                  <td className="px-5 py-3 text-right font-mono tabular-nums">{b.qty_on_hand}</td>
                  <td className="px-5 py-3 text-right font-mono font-bold tabular-nums">{b.qty_available}</td>
                  <td className="px-5 py-3 text-right font-mono tabular-nums">{b.valuation}</td>
                  <td className="px-5 py-3">
                    {b.low_stock ? (
                      <span className="rounded-full bg-rose-50 px-2.5 py-1 text-xs font-bold text-rose-700">LOW STOCK</span>
                    ) : (
                      <span className="rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-bold text-emerald-700">OK</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        </div>
      )}

      {tab === 'products' && (
        <div className="space-y-4">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              createProd.mutate();
            }}
            className="grid grid-cols-1 gap-3 rounded-2xl border border-slate-200 bg-slate-50/70 p-4 sm:grid-cols-2 lg:grid-cols-7 dark:border-slate-800 dark:bg-slate-900"
          >
            <input
              required
              placeholder="SKU *"
              value={sku}
              onChange={(e) => setSku(e.target.value)}
              className="rounded-xl border border-slate-300 bg-white px-3 py-2 font-mono text-sm font-semibold dark:border-slate-700 dark:bg-slate-800"
            />
            <input
              required
              placeholder="Product Name *"
              value={prodName}
              onChange={(e) => setProdName(e.target.value)}
              className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold lg:col-span-2 dark:border-slate-700 dark:bg-slate-800"
            />
            <select
              value={prodType}
              onChange={(e) => setProdType(e.target.value as 'GOODS' | 'SERVICE')}
              className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold dark:border-slate-700 dark:bg-slate-800"
            >
              <option value="GOODS">Goods</option>
              <option value="SERVICE">Service</option>
            </select>
            <input
              required
              type="number"
              step="0.01"
              placeholder="Cost *"
              value={purchaseCost}
              onChange={(e) => setPurchaseCost(e.target.value)}
              className="rounded-xl border border-slate-300 bg-white px-3 py-2 font-mono text-sm font-semibold dark:border-slate-700 dark:bg-slate-800"
            />
            <input
              required
              type="number"
              step="0.01"
              placeholder="Price *"
              value={sellingPrice}
              onChange={(e) => setSellingPrice(e.target.value)}
              className="rounded-xl border border-slate-300 bg-white px-3 py-2 font-mono text-sm font-semibold dark:border-slate-700 dark:bg-slate-800"
            />
            <button
              type="submit"
              disabled={createProd.isPending}
              className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 px-4 py-2 text-sm font-bold text-white"
            >
              <Plus className="h-4 w-4" /> Add Product
            </button>
          </form>
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
              <tr>
                <th className="px-5 py-3.5">SKU</th>
                <th className="px-5 py-3.5">Name</th>
                <th className="px-5 py-3.5">Type</th>
                <th className="px-5 py-3.5 text-right">Purchase Cost</th>
                <th className="px-5 py-3.5 text-right">Selling Price</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(productsQ.data?.data ?? []).map((p) => (
                <tr key={p.id}>
                  <td className="px-5 py-3 font-mono font-bold text-blue-600">{p.sku}</td>
                  <td className="px-5 py-3 font-semibold">{p.name}</td>
                  <td className="px-5 py-3 text-xs font-bold">{p.product_type}</td>
                  <td className="px-5 py-3 text-right font-mono tabular-nums">{p.purchase_cost}</td>
                  <td className="px-5 py-3 text-right font-mono tabular-nums">{p.selling_price}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        </div>
      )}

      {tab === 'warehouses' && (
        <div className="space-y-4">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              createWh.mutate();
            }}
            className="flex flex-wrap gap-3 rounded-2xl border border-slate-200 bg-slate-50/70 p-4 dark:border-slate-800 dark:bg-slate-900"
          >
            <input
              required
              placeholder="Warehouse Code (e.g. WH-EAST)"
              value={whCode}
              onChange={(e) => setWhCode(e.target.value)}
              className="rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-sm font-semibold dark:border-slate-700 dark:bg-slate-800"
            />
            <input
              required
              placeholder="Warehouse Name"
              value={whName}
              onChange={(e) => setWhName(e.target.value)}
              className="flex-1 rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-sm font-semibold dark:border-slate-700 dark:bg-slate-800"
            />
            <button type="submit" className="flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 px-4 py-2 text-sm font-bold text-white">
              <Plus className="h-4 w-4" /> Add Warehouse
            </button>
          </form>
          <div className="grid gap-4 md:grid-cols-3">
            {(warehousesQ.data?.data ?? []).map((w) => (
              <div key={w.id} className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
                <div className="font-mono text-xs font-bold text-indigo-600">{w.code}</div>
                <div className="mt-1 font-display text-lg font-extrabold">{w.name}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === 'mrp' && (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4 dark:border-slate-800">
            <div>
              <h2 className="font-display text-base font-extrabold text-slate-900 dark:text-white">
                Demanded vs Available — MRP & Shortage Analysis
              </h2>
              <p className="text-xs font-medium text-slate-500">
                Explodes open Production Order BOMs & reorder policies against warehouse-level available stock.
              </p>
            </div>
            <span className="rounded-full bg-amber-50 px-3 py-1 text-xs font-bold text-amber-700">
              {(mrpQ.data?.data ?? []).filter((r) => r.status === 'SHORTAGE').length} Shortages
            </span>
          </div>
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
              <tr>
                <th className="px-5 py-3.5">Component / SKU</th>
                <th className="px-5 py-3.5">Source / Warehouses</th>
                <th className="px-5 py-3.5 text-right">Demanded</th>
                <th className="px-5 py-3.5 text-right">Available</th>
                <th className="px-5 py-3.5 text-right">Shortage</th>
                <th className="px-5 py-3.5">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(mrpQ.data?.data ?? []).length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-5 py-8 text-center text-sm text-slate-500">
                    No material shortages detected across open production orders and reorder levels.
                  </td>
                </tr>
              ) : (
                (mrpQ.data?.data ?? []).map((row) => (
                  <tr key={row.product_id}>
                    <td className="px-5 py-3.5">
                      <div className="font-bold text-slate-900 dark:text-white">{row.product_name}</div>
                      <div className="font-mono text-xs text-slate-500">SKU: {row.sku}</div>
                    </td>
                    <td className="px-5 py-3.5 text-xs">
                      <div className="font-semibold text-blue-700 dark:text-blue-400">
                        Ref: {row.source_refs.join(', ')}
                      </div>
                      <div className="text-slate-500">
                        {row.warehouse_stock.length > 0 ? row.warehouse_stock.join(' · ') : 'No warehouse stock'}
                      </div>
                    </td>
                    <td className="px-5 py-3.5 text-right font-mono tabular-nums">{row.demanded_qty}</td>
                    <td className="px-5 py-3.5 text-right font-mono tabular-nums">{row.available_qty}</td>
                    <td className="px-5 py-3.5 text-right font-mono font-bold tabular-nums text-rose-600">
                      {row.shortage_qty}
                    </td>
                    <td className="px-5 py-3.5">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${
                          row.status === 'SHORTAGE'
                            ? 'bg-rose-50 text-rose-700'
                            : 'bg-emerald-50 text-emerald-700'
                        }`}
                      >
                        {row.status}
                      </span>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'ledger' && (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-bold uppercase text-slate-500 dark:bg-slate-800/60">
              <tr>
                <th className="px-5 py-3.5">Time (UTC)</th>
                <th className="px-5 py-3.5">Movement</th>
                <th className="px-5 py-3.5">Source</th>
                <th className="px-5 py-3.5 text-right">Qty Change</th>
                <th className="px-5 py-3.5 text-right">Running Qty</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(ledgerQ.data?.data ?? []).map((l) => (
                <tr key={l.id}>
                  <td className="px-5 py-3 font-mono text-xs text-slate-500">{l.posting_time}</td>
                  <td className="px-5 py-3 font-bold text-blue-600">{l.movement_type}</td>
                  <td className="px-5 py-3 text-xs font-semibold">{l.source_doc_type}</td>
                  <td className="px-5 py-3 text-right font-mono tabular-nums">{l.qty_change}</td>
                  <td className="px-5 py-3 text-right font-mono font-bold tabular-nums">{l.running_qty}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
