import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Bell,
  CheckCircle2,
  CreditCard,
  FileSpreadsheet,
  Globe,
  Mail,
  MessageSquare,
  PhoneCall,
  Settings2,
  Shield,
  Users,
} from 'lucide-react';
import { apiFetch } from '../lib/api';
import { useAuthStore } from '../store/authStore';

interface IntegrationRow {
  id: number;
  provider_type: string;
  provider_name: string;
  is_active: boolean;
  secrets_configured: boolean;
}

const PROVIDERS = [
  { type: 'SMTP', label: 'Email & SMTP Setup', icon: Mail, hint: 'smtp.company.com, port 587, TLS' },
  { type: 'WHATSAPP', label: 'WhatsApp Business Setup', icon: MessageSquare, hint: 'Meta Cloud API phone number ID & token' },
  { type: 'GST_EINVOICE', label: 'GST & E-Invoice Setup', icon: FileSpreadsheet, hint: 'NIC / GSP client ID, GSTIN & API key' },
  { type: 'META_LEAD_ADS', label: 'Meta Lead Ads Setup', icon: Globe, hint: 'Facebook Page ID & webhook verify token' },
  { type: 'TELEPHONY', label: 'Twilio Telephony Setup', icon: PhoneCall, hint: 'Account SID, Auth Token & caller ID' },
  { type: 'PAYMENT_GATEWAY', label: 'Payment Gateway', icon: CreditCard, hint: 'Razorpay / Stripe merchant key & secret' },
  { type: 'SMS', label: 'Notification Master (SMS)', icon: Bell, hint: 'DLT sender ID & SMS gateway key' },
  { type: 'WEBHOOK', label: 'Outbound Webhooks', icon: Settings2, hint: 'Target HTTPS endpoint & HMAC signing secret' },
];

export const TenantConsolePage: React.FC = () => {
  const qc = useQueryClient();
  const { accessToken, activeCompanyId } = useAuthStore();
  const enabled = !!accessToken && !!activeCompanyId;
  const [selectedType, setSelectedType] = useState('SMTP');
  const [providerName, setProviderName] = useState('');
  const [endpointOrHost, setEndpointOrHost] = useState('');
  const [apiKeyOrSecret, setApiKeyOrSecret] = useState('');
  const [feedback, setFeedback] = useState<string | null>(null);

  const { data: integrations = [] } = useQuery<IntegrationRow[]>({
    queryKey: ['tenant-integrations', activeCompanyId],
    queryFn: async () =>
      (await apiFetch<IntegrationRow[]>('/api/v1/admin/integrations', { token: accessToken, companyId: activeCompanyId }))
        .data || [],
    enabled,
  });

  const { data: usersResp } = useQuery({
    queryKey: ['tenant-users-count', activeCompanyId],
    queryFn: async () =>
      apiFetch<Array<{ id: number }>>('/api/v1/admin/users?page=1&page_size=100', {
        token: accessToken,
        companyId: activeCompanyId,
      }),
    enabled: !!accessToken,
  });

  const saveMutation = useMutation({
    mutationFn: async () => {
      await apiFetch('/api/v1/admin/integrations', {
        method: 'POST',
        token: accessToken,
        companyId: activeCompanyId,
        body: JSON.stringify({
          provider_type: selectedType,
          provider_name: providerName.trim(),
          config_payload: {
            endpoint: endpointOrHost.trim(),
            secret_configured: true,
            credential: apiKeyOrSecret.trim(),
          },
        }),
      });
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['tenant-integrations'] });
      setProviderName('');
      setEndpointOrHost('');
      setApiKeyOrSecret('');
      setFeedback(`Saved encrypted ${selectedType} integration to MySQL vault.`);
    },
    onError: (err: unknown) => {
      setFeedback(err instanceof Error ? err.message : 'Failed to save integration configuration.');
    },
  });

  const activeUsers = usersResp?.data?.length ?? 0;
  const activeMeta = PROVIDERS.find((p) => p.type === selectedType) || PROVIDERS[0];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-violet-50 px-3 py-1 text-xs font-bold text-violet-700 dark:bg-violet-950/60 dark:text-violet-300">
            <Shield className="h-3.5 w-3.5" /> Tenant Console & Integration Hub
          </span>
          <h1 className="mt-2 font-display text-3xl font-extrabold text-slate-900 dark:text-white">
            Tenant Console
          </h1>
          <p className="mt-1 text-sm font-medium text-slate-600 dark:text-slate-400">
            Configure encrypted SMTP, WhatsApp, GST/E-Invoice, Meta Lead Ads, Telephony, Payment Gateways & Seat Quotas.
          </p>
        </div>

        <div className="flex items-center gap-3 rounded-2xl border border-slate-200 bg-white px-4 py-3 shadow-xs dark:border-slate-800 dark:bg-slate-900">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-blue-600 to-indigo-600 text-white">
            <Users className="h-5 w-5" />
          </div>
          <div>
            <div className="text-xs font-bold uppercase tracking-wider text-slate-500">Enterprise Plan Seats</div>
            <div className="text-lg font-extrabold text-slate-900 dark:text-white">{activeUsers} / 100 users</div>
          </div>
        </div>
      </div>

      {feedback && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-semibold text-emerald-800 dark:border-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-300">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{feedback}</span>
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Left Navigation List */}
        <div className="space-y-2 lg:col-span-4">
          {PROVIDERS.map((p) => {
            const Icon = p.icon;
            const configured = integrations.some((i) => i.provider_type === p.type);
            const active = selectedType === p.type;
            return (
              <button
                key={p.type}
                onClick={() => {
                  setSelectedType(p.type);
                  setFeedback(null);
                }}
                className={`flex w-full items-center justify-between rounded-2xl border px-4 py-3.5 text-left transition-all ${
                  active
                    ? 'border-blue-500 bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow-sm'
                    : 'border-slate-200 bg-white text-slate-800 hover:border-blue-300 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-100'
                }`}
              >
                <span className="flex items-center gap-3">
                  <Icon className="h-4 w-4 shrink-0" />
                  <span className="text-sm font-bold">{p.label}</span>
                </span>
                {configured && (
                  <span
                    className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                      active ? 'bg-white/20 text-white' : 'bg-emerald-100 text-emerald-700'
                    }`}
                  >
                    Configured
                  </span>
                )}
              </button>
            );
          })}
        </div>

        {/* Right Configuration Form + Vault Directory */}
        <div className="space-y-6 lg:col-span-8">
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900">
            <h2 className="font-display text-xl font-extrabold text-slate-900 dark:text-white">{activeMeta.label}</h2>
            <p className="mt-1 text-xs font-medium text-slate-500">
              Credentials are encrypted at rest in MySQL and never returned in plaintext API responses. ({activeMeta.hint})
            </p>

            <form
              className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2"
              onSubmit={(e) => {
                e.preventDefault();
                if (!providerName.trim()) return;
                saveMutation.mutate();
              }}
            >
              <div>
                <label className="mb-1 block text-xs font-bold uppercase text-slate-600 dark:text-slate-400">
                  Configuration Name *
                </label>
                <input
                  required
                  value={providerName}
                  onChange={(e) => setProviderName(e.target.value)}
                  placeholder={`e.g. Primary ${selectedType}`}
                  className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm font-medium outline-none focus:border-blue-500 dark:border-slate-700 dark:bg-slate-950"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-bold uppercase text-slate-600 dark:text-slate-400">
                  Host / Endpoint / Account ID
                </label>
                <input
                  value={endpointOrHost}
                  onChange={(e) => setEndpointOrHost(e.target.value)}
                  placeholder="https://api.provider.com or host"
                  className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm font-medium outline-none focus:border-blue-500 dark:border-slate-700 dark:bg-slate-950"
                />
              </div>
              <div className="sm:col-span-2">
                <label className="mb-1 block text-xs font-bold uppercase text-slate-600 dark:text-slate-400">
                  API Key / Auth Token / Password (Encrypted Vault)
                </label>
                <input
                  type="password"
                  value={apiKeyOrSecret}
                  onChange={(e) => setApiKeyOrSecret(e.target.value)}
                  placeholder="Enter secret token (stored encrypted)"
                  className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm font-medium outline-none focus:border-blue-500 dark:border-slate-700 dark:bg-slate-950"
                />
              </div>
              <div className="sm:col-span-2 flex justify-end">
                <button
                  type="submit"
                  disabled={saveMutation.isPending}
                  className="rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 px-5 py-2.5 text-sm font-bold text-white shadow-sm hover:opacity-95 disabled:opacity-50"
                >
                  {saveMutation.isPending ? 'Encrypting & Saving...' : 'Save Integration'}
                </button>
              </div>
            </form>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900">
            <h3 className="font-display text-lg font-extrabold text-slate-900 dark:text-white">
              Active Company Integrations ({integrations.length})
            </h3>
            <div className="mt-4 overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-slate-200 text-xs font-bold uppercase text-slate-500 dark:border-slate-800">
                    <th className="py-2.5 pr-4">Provider Type</th>
                    <th className="py-2.5 pr-4">Name</th>
                    <th className="py-2.5 pr-4">Vault Status</th>
                    <th className="py-2.5">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {integrations.length === 0 ? (
                    <tr>
                      <td colSpan={4} className="py-6 text-center text-sm text-slate-500">
                        No integrations configured yet for this company. Add one above.
                      </td>
                    </tr>
                  ) : (
                    integrations.map((row) => (
                      <tr key={row.id}>
                        <td className="py-3 pr-4 font-bold text-slate-800 dark:text-slate-200">{row.provider_type}</td>
                        <td className="py-3 pr-4 font-medium text-slate-600 dark:text-slate-300">{row.provider_name}</td>
                        <td className="py-3 pr-4">
                          <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-bold text-indigo-700">
                            Encrypted Secret Stored
                          </span>
                        </td>
                        <td className="py-3">
                          <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-bold text-emerald-700">
                            {row.is_active ? 'Active' : 'Inactive'}
                          </span>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
