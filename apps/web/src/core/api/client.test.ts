import { beforeEach, describe, expect, it, vi } from "vitest";

import { apiRequest } from "./client";
import { useAuthStore } from "@/core/stores/authStore";

describe("apiRequest client", () => {
  beforeEach(() => {
    useAuthStore.getState().clearSession();
    vi.restoreAllMocks();
  });

  it("refreshes access token once on 401 and retries request", async () => {
    useAuthStore.setState({
      accessToken: "expired-access",
      refreshToken: "valid-refresh",
      user: {
        id: "u1",
        email: "a@nexus.os",
        username: "alice",
        display_name: "Alice",
        bio: null,
        timezone: "UTC",
        role: "user",
        created_at: "2026-12-18T00:00:00Z",
      },
    });

    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ error: { code: "TOKEN_EXPIRED", message: "Expired" } }), {
          status: 401,
        }),
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            access_token: "fresh-access",
            refresh_token: "fresh-refresh",
            token_type: "bearer",
            expires_in: 900,
            user: useAuthStore.getState().user,
          }),
          { status: 200 },
        ),
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ ok: true }), { status: 200 }),
      );

    const res = await apiRequest<{ ok: boolean }>("/auth/me");
    expect(res.ok).toBe(true);
    expect(fetchMock).toHaveBeenCalledTimes(3);
    expect(useAuthStore.getState().accessToken).toBe("fresh-access");
  });
});
