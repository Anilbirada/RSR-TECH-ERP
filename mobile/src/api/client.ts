export const API_BASE_URL = process.env.EXPO_PUBLIC_API_URL || 'http://10.0.2.2:8000';

export interface MobileSession {
  accessToken: string;
  refreshToken: string;
  tenantSlug: string;
  tenantName: string;
  userName: string;
  companyId: number | null;
}

export async function mobileApi<T>(
  path: string,
  options: RequestInit & { token?: string; companyId?: number | null } = {}
): Promise<T> {
  const { token, companyId, headers, ...rest } = options;
  const reqHeaders: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(headers as Record<string, string>),
  };
  if (token) reqHeaders['Authorization'] = `Bearer ${token}`;
  if (companyId) reqHeaders['X-Company-Id'] = String(companyId);

  const res = await fetch(`${API_BASE_URL}${path}`, { ...rest, headers: reqHeaders });
  const body = await res.json();
  if (!res.ok || !body.success) {
    throw new Error(body?.error?.message || `API Error (${res.status})`);
  }
  return body.data as T;
}
