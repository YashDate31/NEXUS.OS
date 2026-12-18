import { useAuthStore } from "@/core/stores/authStore";
import type { ApiErrorPayload, AuthTokenResponse } from "@/core/types/api";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

export class ApiClientError extends Error {
  status: number;
  code: string;
  requestId?: string;

  constructor(
    message: string,
    status: number,
    code = "REQUEST_FAILED",
    requestId?: string,
  ) {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.code = code;
    this.requestId = requestId;
  }
}

let inflightRefresh: Promise<boolean> | null = null;

async function refreshSession(): Promise<boolean> {
  if (inflightRefresh) return inflightRefresh;

  inflightRefresh = (async () => {
    const { refreshToken, setSession, clearSession } = useAuthStore.getState();
    if (!refreshToken) {
      clearSession();
      return false;
    }

    try {
      const response = await fetch(`${API_BASE_URL}/auth/refresh`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: refreshToken }),
      });
      if (!response.ok) {
        clearSession();
        return false;
      }
      const data = (await response.json()) as AuthTokenResponse;
      setSession(data);
      return true;
    } catch {
      clearSession();
      return false;
    } finally {
      inflightRefresh = null;
    }
  })();

  return inflightRefresh;
}

export interface RequestOptions extends Omit<RequestInit, "body"> {
  body?: unknown;
  skipAuth?: boolean;
}

/** Typed HTTP client with automatic Bearer injection and single-flight token refresh. */
export async function apiRequest<T>(
  path: string,
  options: RequestOptions = {},
): Promise<T> {
  const { body, skipAuth = false, headers, ...rest } = options;
  const authState = useAuthStore.getState();

  const buildHeaders = (token: string | null): HeadersInit => {
    const base: Record<string, string> = {};
    if (!(body instanceof FormData)) {
      base["Content-Type"] = "application/json";
    }
    if (!skipAuth && token) {
      base.Authorization = `Bearer ${token}`;
    }
    return { ...base, ...(headers as Record<string, string> | undefined) };
  };

  const execute = (token: string | null) =>
    fetch(`${API_BASE_URL}${path}`, {
      ...rest,
      headers: buildHeaders(token),
      body:
        body === undefined
          ? undefined
          : body instanceof FormData
            ? body
            : JSON.stringify(body),
    });

  let response = await execute(authState.accessToken);

  if (response.status === 401 && !skipAuth && authState.refreshToken) {
    const refreshed = await refreshSession();
    if (refreshed) {
      response = await execute(useAuthStore.getState().accessToken);
    }
  }

  if (!response.ok) {
    let payload: ApiErrorPayload | null = null;
    try {
      payload = (await response.json()) as ApiErrorPayload;
    } catch {
      payload = null;
    }
    throw new ApiClientError(
      payload?.error?.message ?? `Request failed with status ${response.status}`,
      response.status,
      payload?.error?.code ?? "HTTP_ERROR",
      payload?.error?.request_id,
    );
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

export { API_BASE_URL };
