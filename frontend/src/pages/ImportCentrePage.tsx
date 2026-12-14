import React, { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { AlertCircle, CheckCircle2, Download, Upload } from 'lucide-react';
import { apiFetch } from '../lib/api';
import { useAuthStore } from '../store/authStore';

const TEMPLATES: Record<string, { label: string; sample: string }> = {
  products: {
    label: 'Products (SKU, Name, Type, Purchase Cost, Selling Price, Reorder)',
    sample: 'sku,name,product_type,purchase_cost,selling_price,reorder_level\nSKU-1001,Industrial Drill,GOODS,2500.00,3900.00,10\nSKU-1002,Annual Maintenance,SERVICE,0.00,12000.00,0',
  },
  customers: {
    label: 'Customers (Code, Name, Customer Type)',
    sample: 'code,name,customer_type\nCUST-501,Apex Global Corp,CORPORATE\nCUST-502,Rohan Traders,INDIVIDUAL',
  },
  suppliers: {
    label: 'Suppliers (Code, Name)',
    sample: 'code,name\nSUP-501,Precision Metals Pvt Ltd\nSUP-502,Global Packaging Co',
  },
};

interface ImportResult {
  entity_type: string;
  dry_run: boolean;
  valid_count: number;
  imported_count: number;
  error_count: number;
  errors: Array<{ row: number; reason: string }>;
}

export const ImportCentrePage: React.FC = () => {
  const { accessToken, activeCompanyId } = useAuthStore();
  const [entityType, setEntityType] = useState<'products' | 'customers' | 'suppliers'>('products');
  const [csvText, setCsvText] = useState(TEMPLATES.products.sample);
  const [result, setResult] = useState<ImportResult | null>(null);

  const runImport = useMutation({
    mutationFn: (dry_run: boolean) =>
      apiFetch<ImportResult>(`/api/v1/admin/import/${entityType}`, {
        method: 'POST',
        token: accessToken,
        companyId: activeCompanyId,
        body: JSON.stringify({ csv_text: csvText, dry_run }),
      }),
    onSuccess: (res) => setResult(res.data ?? null),
  });

  const downloadTemplate = () => {
    const blob = new Blob([TEMPLATES[entityType].sample], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `rsr_${entityType}_template.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div>
        <span className="inline-flex items-center gap-1.5 rounded-full bg-blue-50 px-3 py-1 text-xs font-bold text-blue-700 dark:bg-blue-950/60 dark:text-blue-300">
          <Upload className="h-3.5 w-3.5" /> Enterprise Data Migration
        </span>
        <h1 className="mt-2 font-display text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
          CSV & Excel Import Centre
        </h1>
        <p className="mt-1 text-sm font-medium text-slate-500">
          Download templates, run dry-run validation with duplicate & error reporting, and bulk-import master data into MySQL.
        </p>
      </div>

      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap gap-2">
            {(['products', 'customers', 'suppliers'] as const).map((k) => (
              <button
                key={k}
                onClick={() => {
                  setEntityType(k);
                  setCsvText(TEMPLATES[k].sample);
                  setResult(null);
                }}
                className={`rounded-xl px-4 py-2 text-xs font-bold uppercase ${
                  entityType === k
                    ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white'
                    : 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300'
                }`}
              >
                {k}
              </button>
            ))}
          </div>

          <button
            type="button"
            onClick={downloadTemplate}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 px-3.5 py-2 text-xs font-bold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200"
          >
            <Download className="h-3.5 w-3.5" /> Download CSV Template
          </button>
        </div>

        <div className="mt-4">
          <label className="mb-1 block text-xs font-bold uppercase text-slate-500">
            CSV Data — {TEMPLATES[entityType].label}
          </label>
          <textarea
            rows={8}
            value={csvText}
            onChange={(e) => setCsvText(e.target.value)}
            className="w-full rounded-xl border border-slate-300 bg-slate-50 p-3 font-mono text-xs font-medium text-slate-900 outline-none focus:border-blue-500 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
          />
        </div>

        <div className="mt-4 flex flex-wrap justify-end gap-3">
          <button
            type="button"
            disabled={runImport.isPending}
            onClick={() => runImport.mutate(true)}
            className="rounded-xl border border-blue-600 px-4 py-2.5 text-xs font-bold text-blue-700 hover:bg-blue-50"
          >
            Validate Only (Dry Run)
          </button>
          <button
            type="button"
            disabled={runImport.isPending}
            onClick={() => runImport.mutate(false)}
            className="rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 px-5 py-2.5 text-xs font-bold text-white shadow-xs hover:opacity-95"
          >
            {runImport.isPending ? 'Processing...' : 'Validate & Import to MySQL'}
          </button>
        </div>
      </div>

      {result && (
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900">
          <div className="flex flex-wrap items-center gap-4">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-xs font-bold text-emerald-700">
              <CheckCircle2 className="h-4 w-4" />
              {result.dry_run
                ? `Valid Rows Ready: ${result.valid_count}`
                : `Imported into MySQL: ${result.imported_count}`}
            </span>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-rose-50 px-3 py-1 text-xs font-bold text-rose-700">
              <AlertCircle className="h-4 w-4" /> Validation Errors: {result.error_count}
            </span>
          </div>

          {result.errors.length > 0 && (
            <div className="mt-4 space-y-1.5">
              <div className="text-xs font-extrabold uppercase text-rose-600">Row Error Report (Never Silently Ignored)</div>
              {result.errors.map((err, i) => (
                <div key={i} className="rounded-lg bg-rose-50 px-3 py-2 text-xs font-semibold text-rose-800">
                  Row {err.row}: {err.reason}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
