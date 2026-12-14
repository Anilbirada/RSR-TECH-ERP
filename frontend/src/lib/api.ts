export interface ApiEnvelope<T> {
  success: boolean;
  data: T;
  pagination?: {
    page: number;
    page_size: number;
    total_items: number;
    total_pages: number;
    has_next: boolean;
  };
  error?: {
    code: string;
    message: string;
    details?: Array<{ field: string; reason: string }>;
  };
}

export class ApiClientError extends Error {
  code: string;
  status: number;
  constructor(code: string, message: string, status: number) {
    super(message);
    this.code = code;
    this.status = status;
  }
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit & { token?: string | null; companyId?: number | null } = {}
): Promise<ApiEnvelope<T>> {
  const { token, companyId, headers, ...rest } = options;
  const reqHeaders: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(headers as Record<string, string>),
  };
  if (token) reqHeaders['Authorization'] = `Bearer ${token}`;
  if (companyId) reqHeaders['X-Company-Id'] = String(companyId);

  const res = await fetch(path, { ...rest, headers: reqHeaders });
  const json = (await res.json()) as ApiEnvelope<T>;
  if (!res.ok || !json.success) {
    throw new ApiClientError(
      json.error?.code || 'API_ERROR',
      json.error?.message || `Request failed (${res.status})`,
      res.status
    );
  }
  return json;
}
