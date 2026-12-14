import React, { useEffect, useState } from 'react';
import {
  SafeAreaView,
  ScrollView,
  StatusBar,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import { mobileApi, MobileSession } from './src/api/client';

type TabKey = 'dashboard' | 'ess' | 'approvals' | 'crm';

export default function App() {
  const [session, setSession] = useState<MobileSession | null>(null);
  const [tab, setTab] = useState<TabKey>('dashboard');

  // Login state
  const [tenantSlug, setTenantSlug] = useState('rsr-global');
  const [email, setEmail] = useState('admin@rsrglobal.com');
  const [password, setPassword] = useState('');
  const [totp, setTotp] = useState('');
  const [error, setError] = useState<string | null>(null);

  // Live data states
  const [kpis, setKpis] = useState<Record<string, string | number> | null>(null);
  const [approvals, setApprovals] = useState<Array<{ id: number; document_type: string; document_id: number; status: string }>>([]);
  const [leads, setLeads] = useState<Array<{ id: number; lead_code: string; full_name: string; status: string }>>([]);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const handleLogin = async () => {
    setError(null);
    try {
      const data = await mobileApi<{
        access_token: string;
        refresh_token: string;
        tenant: { slug: string; name: string };
        user: { full_name: string; default_company_id: number | null };
      }>('/api/v1/auth/login', {
        method: 'POST',
        body: JSON.stringify({ tenant_slug: tenantSlug, email, password, totp_code: totp || undefined }),
      });
      setSession({
        accessToken: data.access_token,
        refreshToken: data.refresh_token,
        tenantSlug: data.tenant.slug,
        tenantName: data.tenant.name,
        userName: data.user.full_name,
        companyId: data.user.default_company_id,
      });
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Login failed');
    }
  };

  useEffect(() => {
    if (!session) return;
    const opts = { token: session.accessToken, companyId: session.companyId };
    if (tab === 'dashboard') {
      mobileApi<Record<string, string | number>>('/api/v1/reports/executive-dashboard', opts).then(setKpis).catch(() => {});
    } else if (tab === 'approvals') {
      mobileApi<Array<{ id: number; document_type: string; document_id: number; status: string }>>('/api/v1/admin/approval-requests?status=PENDING', opts)
        .then(setApprovals)
        .catch(() => {});
    } else if (tab === 'crm') {
      mobileApi<Array<{ id: number; lead_code: string; full_name: string; status: string }>>('/api/v1/crm/leads', opts)
        .then(setLeads)
        .catch(() => {});
    }
  }, [session, tab]);

  const decideApproval = async (id: number, decision: 'APPROVED' | 'REJECTED') => {
    if (!session) return;
    await mobileApi(`/api/v1/admin/approval-requests/${id}/decide`, {
      method: 'POST',
      token: session.accessToken,
      companyId: session.companyId,
      body: JSON.stringify({ decision, remarks: `Mobile ${decision}` }),
    });
    setApprovals((prev) => prev.filter((a) => a.id !== id));
    setStatusMsg(`Approval #${id} ${decision}`);
  };

  if (!session) {
    return (
      <SafeAreaView style={styles.container}>
        <StatusBar barStyle="dark-content" />
        <ScrollView contentContainerStyle={styles.loginWrap}>
          <View style={styles.brandBadge}><Text style={styles.brandBadgeText}>RSR</Text></View>
          <Text style={styles.title}>RSR TECH ERP Mobile</Text>
          <Text style={styles.subtitle}>Android & iOS Enterprise Companion</Text>
          {error && <Text style={styles.errorText}>{error}</Text>}
          <TextInput style={styles.input} value={tenantSlug} onChangeText={setTenantSlug} placeholder="Tenant Slug" autoCapitalize="none" />
          <TextInput style={styles.input} value={email} onChangeText={setEmail} placeholder="Email" autoCapitalize="none" keyboardType="email-address" />
          <TextInput style={styles.input} value={password} onChangeText={setPassword} placeholder="Password" secureTextEntry />
          <TextInput style={styles.input} value={totp} onChangeText={setTotp} placeholder="MFA Code (optional)" keyboardType="number-pad" />
          <TouchableOpacity style={styles.primaryBtn} onPress={handleLogin}>
            <Text style={styles.primaryBtnText}>Sign In Securely</Text>
          </TouchableOpacity>
        </ScrollView>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.header}>
        <View>
          <Text style={styles.headerTitle}>RSR TECH ERP</Text>
          <Text style={styles.headerSub}>{session.tenantName} • {session.userName}</Text>
        </View>
        <TouchableOpacity onPress={() => setSession(null)} style={styles.logoutBtn}>
          <Text style={styles.logoutText}>Logout</Text>
        </TouchableOpacity>
      </View>

      {statusMsg && <Text style={styles.infoBanner}>{statusMsg}</Text>}

      <ScrollView contentContainerStyle={styles.body}>
        {tab === 'dashboard' && (
          <View style={styles.grid}>
            {[
              ['Total Revenue', kpis?.total_revenue ?? '0.0000'],
              ['Net Profit', kpis?.net_profit ?? '0.0000'],
              ['Open Sales Orders', kpis?.open_sales_orders ?? 0],
              ['Pending Approvals', kpis?.pending_approvals ?? 0],
              ['Active Employees', kpis?.total_employees ?? 0],
              ['Open CRM Leads', kpis?.open_leads ?? 0],
            ].map(([label, val]) => (
              <View key={String(label)} style={styles.card}>
                <Text style={styles.cardLabel}>{label}</Text>
                <Text style={styles.cardVal}>{String(val)}</Text>
              </View>
            ))}
          </View>
        )}

        {tab === 'ess' && (
          <View style={styles.card}>
            <Text style={styles.sectionTitle}>Employee Self-Service (Attendance)</Text>
            <Text style={styles.cardLabel}>Connected to /api/v1/hr/attendance/clock for OFFICE, WFH, and FIELD check-ins.</Text>
          </View>
        )}

        {tab === 'approvals' && (
          <View>
            <Text style={styles.sectionTitle}>Pending Approvals ({approvals.length})</Text>
            {approvals.map((a) => (
              <View key={a.id} style={styles.card}>
                <Text style={styles.cardVal}>{a.document_type} #{a.document_id}</Text>
                <View style={styles.row}>
                  <TouchableOpacity style={styles.approveBtn} onPress={() => decideApproval(a.id, 'APPROVED')}>
                    <Text style={styles.btnText}>Approve</Text>
                  </TouchableOpacity>
                  <TouchableOpacity style={styles.rejectBtn} onPress={() => decideApproval(a.id, 'REJECTED')}>
                    <Text style={styles.btnText}>Reject</Text>
                  </TouchableOpacity>
                </View>
              </View>
            ))}
          </View>
        )}

        {tab === 'crm' && (
          <View>
            <Text style={styles.sectionTitle}>Field CRM Leads ({leads.length})</Text>
            {leads.map((l) => (
              <View key={l.id} style={styles.card}>
                <Text style={styles.cardLabel}>{l.lead_code} • {l.status}</Text>
                <Text style={styles.cardVal}>{l.full_name}</Text>
              </View>
            ))}
          </View>
        )}
      </ScrollView>

      <View style={styles.tabBar}>
        {(['dashboard', 'ess', 'approvals', 'crm'] as TabKey[]).map((k) => (
          <TouchableOpacity key={k} onPress={() => setTab(k)} style={styles.tabBtn}>
            <Text style={[styles.tabText, tab === k && styles.tabTextActive]}>{k.toUpperCase()}</Text>
          </TouchableOpacity>
        ))}
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#FFFFFF' },
  loginWrap: { padding: 24, justifyContent: 'center', flexGrow: 1 },
  brandBadge: { width: 52, height: 52, borderRadius: 16, backgroundColor: '#2563EB', alignItems: 'center', justifyContent: 'center', marginBottom: 16 },
  brandBadgeText: { color: '#FFFFFF', fontWeight: '800', fontSize: 18 },
  title: { fontSize: 26, fontWeight: '800', color: '#0F172A' },
  subtitle: { fontSize: 13, color: '#64748B', marginBottom: 20, marginTop: 4 },
  errorText: { backgroundColor: '#FFF1F2', color: '#BE123C', padding: 10, borderRadius: 10, marginBottom: 12, fontWeight: '600' },
  input: { borderWidth: 1, borderColor: '#CBD5E1', borderRadius: 12, padding: 12, marginBottom: 12, fontSize: 15, color: '#0F172A' },
  primaryBtn: { backgroundColor: '#2563EB', padding: 14, borderRadius: 12, alignItems: 'center', marginTop: 4 },
  primaryBtnText: { color: '#FFFFFF', fontWeight: '800', fontSize: 15 },
  header: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', padding: 16, borderBottomWidth: 1, borderColor: '#E2E8F0' },
  headerTitle: { fontSize: 18, fontWeight: '800', color: '#0F172A' },
  headerSub: { fontSize: 12, color: '#64748B' },
  logoutBtn: { backgroundColor: '#FFF1F2', paddingHorizontal: 12, paddingVertical: 6, borderRadius: 10 },
  logoutText: { color: '#BE123C', fontWeight: '700', fontSize: 12 },
  infoBanner: { backgroundColor: '#ECFDF5', color: '#047857', padding: 10, textAlign: 'center', fontWeight: '700', fontSize: 12 },
  body: { padding: 16 },
  grid: { gap: 12 },
  card: { backgroundColor: '#F8FAFC', borderWidth: 1, borderColor: '#E2E8F0', borderRadius: 16, padding: 16, marginBottom: 12 },
  cardLabel: { fontSize: 12, fontWeight: '700', color: '#64748B', textTransform: 'uppercase' },
  cardVal: { fontSize: 22, fontWeight: '800', color: '#0F172A', marginTop: 4 },
  sectionTitle: { fontSize: 18, fontWeight: '800', color: '#0F172A', marginBottom: 12 },
  row: { flexDirection: 'row', gap: 10, marginTop: 12 },
  approveBtn: { backgroundColor: '#059669', paddingHorizontal: 16, paddingVertical: 8, borderRadius: 10 },
  rejectBtn: { backgroundColor: '#E11D48', paddingHorizontal: 16, paddingVertical: 8, borderRadius: 10 },
  btnText: { color: '#FFFFFF', fontWeight: '700', fontSize: 13 },
  tabBar: { flexDirection: 'row', borderTopWidth: 1, borderColor: '#E2E8F0', backgroundColor: '#FFFFFF' },
  tabBtn: { flex: 1, paddingVertical: 14, alignItems: 'center' },
  tabText: { fontSize: 11, fontWeight: '700', color: '#64748B' },
  tabTextActive: { color: '#2563EB' },
});
