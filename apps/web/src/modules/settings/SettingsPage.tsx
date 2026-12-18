import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { KeyRound, Shield, Sliders, Sparkles, Trash2, User } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";

import { ErrorPanel } from "@/components/feedback/ErrorPanel";
import { LoadingSkeleton } from "@/components/feedback/LoadingSkeleton";
import { GlassCard } from "@/components/ui/GlassCard";
import { Input } from "@/components/ui/Input";
import { NeonButton } from "@/components/ui/NeonButton";
import { Select } from "@/components/ui/Select";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { Tabs } from "@/components/ui/Tabs";
import { Textarea } from "@/components/ui/Textarea";
import { apiRequest, ApiClientError } from "@/core/api/client";
import { useAuthStore } from "@/core/stores/authStore";
import type { SessionRead, SettingsRead, UserSummary } from "@/core/types/api";

type SettingsTab = "profile" | "ai" | "appearance" | "sessions";

/** Full user profile, AI config, theme, privacy, and session management panel. */
export function SettingsPage() {
  const queryClient = useQueryClient();
  const { user, setUser } = useAuthStore();
  const [activeTab, setActiveTab] = useState<SettingsTab>("profile");
  const [feedback, setFeedback] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const settingsQuery = useQuery({
    queryKey: ["user-settings"],
    queryFn: () => apiRequest<SettingsRead>("/users/me/settings"),
  });

  const sessionsQuery = useQuery({
    queryKey: ["auth-sessions"],
    queryFn: () => apiRequest<SessionRead[]>("/auth/sessions"),
  });

  const [displayName, setDisplayName] = useState(user?.display_name ?? "");
  const [bio, setBio] = useState(user?.bio ?? "");
  const [timezone, setTimezone] = useState(user?.timezone ?? "UTC");

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");

  const [provider, setProvider] = useState("mock");
  const [model, setModel] = useState("nexus-mock-v1");
  const [systemPrompt, setSystemPrompt] = useState("");
  const [newKeyProvider, setNewKeyProvider] = useState("openai");
  const [newKeySecret, setNewKeySecret] = useState("");

  const [accentIntensity, setAccentIntensity] = useState("balanced");
  const [glassmorphism, setGlassmorphism] = useState(true);
  const [aiIncludeNotes, setAiIncludeNotes] = useState(true);
  const [aiIncludeVault, setAiIncludeVault] = useState(true);

  useEffect(() => {
    if (user) {
      setDisplayName(user.display_name);
      setBio(user.bio ?? "");
      setTimezone(user.timezone);
    }
  }, [user]);

  useEffect(() => {
    const s = settingsQuery.data;
    if (!s) return;
    setProvider(s.default_provider);
    setModel(s.default_model);
    setSystemPrompt(s.system_prompt ?? "");
    setAccentIntensity(s.theme_prefs.accent_intensity ?? "balanced");
    setGlassmorphism(s.theme_prefs.glassmorphism ?? true);
    setAiIncludeNotes(s.privacy_prefs.ai_include_notes ?? true);
    setAiIncludeVault(s.privacy_prefs.ai_include_vault ?? true);
  }, [settingsQuery.data]);

  const profileMutation = useMutation({
    mutationFn: () =>
      apiRequest<UserSummary>("/users/me/profile", {
        method: "PATCH",
        body: { display_name: displayName, bio, timezone },
      }),
    onSuccess: (updated) => {
      setUser(updated);
      setActionError(null);
      setFeedback("Profile updated.");
    },
    onError: (err) => {
      setFeedback(null);
      setActionError(
        err instanceof ApiClientError ? err.message : "Failed to update profile.",
      );
    },
  });

  const passwordMutation = useMutation({
    mutationFn: () =>
      apiRequest<void>("/users/me/password", {
        method: "POST",
        body: {
          current_password: currentPassword,
          new_password: newPassword,
        },
      }),
    onSuccess: () => {
      setCurrentPassword("");
      setNewPassword("");
      setActionError(null);
      setFeedback("Password updated cleanly.");
    },
    onError: (err) => {
      setFeedback(null);
      setActionError(
        err instanceof ApiClientError ? err.message : "Password change failed.",
      );
    },
  });

  const settingsMutation = useMutation({
    mutationFn: (body: Record<string, unknown>) =>
      apiRequest<SettingsRead>("/users/me/settings", {
        method: "PATCH",
        body,
      }),
    onSuccess: (updated) => {
      queryClient.setQueryData(["user-settings"], updated);
      setNewKeySecret("");
      setActionError(null);
      setFeedback("Settings saved.");
    },
    onError: (err) => {
      setFeedback(null);
      setActionError(
        err instanceof ApiClientError ? err.message : "Failed to save settings.",
      );
    },
  });

  const revokeSessionMutation = useMutation({
    mutationFn: (sessionId: string) =>
      apiRequest<void>(`/auth/sessions/${sessionId}`, { method: "DELETE" }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["auth-sessions"] });
      setFeedback("Session revoked.");
    },
  });

  const revokeOthersMutation = useMutation({
    mutationFn: () =>
      apiRequest<{ revoked_count: number }>("/auth/sessions/others", {
        method: "DELETE",
      }),
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ["auth-sessions"] });
      setFeedback(`Revoked ${res.revoked_count} other session(s).`);
    },
  });

  const handleProfileSubmit = (e: FormEvent) => {
    e.preventDefault();
    profileMutation.mutate();
  };

  const handlePasswordSubmit = (e: FormEvent) => {
    e.preventDefault();
    passwordMutation.mutate();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-semibold text-[#F5F3FF]">
            System Settings
          </h2>
          <p className="text-sm text-[#9693A7]">
            Manage identity, encrypted AI keys, interface density, and active sessions.
          </p>
        </div>
        <Tabs
          value={activeTab}
          onChange={setActiveTab}
          items={[
            { id: "profile", label: "Profile & Security" },
            { id: "ai", label: "AI Providers" },
            { id: "appearance", label: "Theme & Privacy" },
            { id: "sessions", label: "Sessions" },
          ]}
        />
      </div>

      {feedback ? (
        <div className="rounded-xl border border-[#10B981]/40 bg-[#10B981]/10 px-4 py-2.5 text-sm text-[#34D399]">
          {feedback}
        </div>
      ) : null}

      {actionError ? <ErrorPanel message={actionError} /> : null}

      {activeTab === "profile" ? (
        <div className="grid gap-6 lg:grid-cols-2">
          <GlassCard>
            <div className="mb-4 flex items-center gap-2 text-sm font-semibold text-[#F5F3FF]">
              <User className="h-4 w-4 text-[#C084FC]" />
              Operator Profile
            </div>
            <form onSubmit={handleProfileSubmit} className="space-y-4">
              <Input
                label="Display Name"
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                required
              />
              <Textarea
                label="Bio"
                rows={3}
                value={bio}
                onChange={(e) => setBio(e.target.value)}
                placeholder="Role, focus areas, or system notes..."
              />
              <Input
                label="Timezone"
                value={timezone}
                onChange={(e) => setTimezone(e.target.value)}
              />
              <NeonButton type="submit" isLoading={profileMutation.isPending}>
                Save Profile
              </NeonButton>
            </form>
          </GlassCard>

          <GlassCard>
            <div className="mb-4 flex items-center gap-2 text-sm font-semibold text-[#F5F3FF]">
              <KeyRound className="h-4 w-4 text-[#C084FC]" />
              Change Password
            </div>
            <form onSubmit={handlePasswordSubmit} className="space-y-4">
              <Input
                label="Current Password"
                type="password"
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                required
              />
              <Input
                label="New Password"
                type="password"
                minLength={8}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                required
              />
              <NeonButton
                type="submit"
                variant="secondary"
                isLoading={passwordMutation.isPending}
              >
                Update Password
              </NeonButton>
            </form>
          </GlassCard>
        </div>
      ) : null}

      {activeTab === "ai" ? (
        settingsQuery.isLoading ? (
          <GlassCard>
            <LoadingSkeleton lines={5} />
          </GlassCard>
        ) : settingsQuery.isError ? (
          <ErrorPanel
            message="Failed to load AI configuration."
            onRetry={() => settingsQuery.refetch()}
          />
        ) : (
          <div className="grid gap-6 lg:grid-cols-2">
            <GlassCard>
              <div className="mb-4 flex items-center gap-2 text-sm font-semibold text-[#F5F3FF]">
                <Sparkles className="h-4 w-4 text-[#C084FC]" />
                Default AI Runtime
              </div>
              <div className="space-y-4">
                <Select
                  label="Provider"
                  value={provider}
                  onChange={(e) => setProvider(e.target.value)}
                  options={[
                    { label: "NEXUS Mock (Offline/CI)", value: "mock" },
                    { label: "OpenAI", value: "openai" },
                    { label: "Anthropic", value: "anthropic" },
                    { label: "Google Gemini", value: "gemini" },
                    { label: "Ollama (Local)", value: "ollama" },
                  ]}
                />
                <Input
                  label="Default Model"
                  value={model}
                  onChange={(e) => setModel(e.target.value)}
                />
                <Textarea
                  label="Custom System Prompt"
                  rows={3}
                  value={systemPrompt}
                  onChange={(e) => setSystemPrompt(e.target.value)}
                  placeholder="Optional instructions prepended to NEXUS AI conversations..."
                />
                <NeonButton
                  isLoading={settingsMutation.isPending}
                  onClick={() =>
                    settingsMutation.mutate({
                      default_provider: provider,
                      default_model: model,
                      system_prompt: systemPrompt,
                    })
                  }
                >
                  Save AI Defaults
                </NeonButton>
              </div>
            </GlassCard>

            <GlassCard>
              <div className="mb-4 flex items-center gap-2 text-sm font-semibold text-[#F5F3FF]">
                <Shield className="h-4 w-4 text-[#C084FC]" />
                Encrypted Provider API Keys
              </div>
              <div className="space-y-4">
                <Select
                  label="Provider Key Target"
                  value={newKeyProvider}
                  onChange={(e) => setNewKeyProvider(e.target.value)}
                  options={[
                    { label: "OpenAI", value: "openai" },
                    { label: "Anthropic", value: "anthropic" },
                    { label: "Google Gemini", value: "gemini" },
                  ]}
                />
                <Input
                  label="API Key (stored encrypted, never displayed in full)"
                  type="password"
                  value={newKeySecret}
                  onChange={(e) => setNewKeySecret(e.target.value)}
                  placeholder="sk-..."
                />
                <NeonButton
                  variant="secondary"
                  disabled={!newKeySecret.trim()}
                  isLoading={settingsMutation.isPending}
                  onClick={() =>
                    settingsMutation.mutate({
                      api_keys: { [newKeyProvider]: newKeySecret.trim() },
                    })
                  }
                >
                  Encrypt & Store Key
                </NeonButton>

                <div className="space-y-2 border-t border-[#29263A] pt-4">
                  <p className="font-mono text-xs uppercase text-[#9693A7]">
                    Configured Keys
                  </p>
                  {Object.entries(
                    settingsQuery.data?.configured_api_keys ?? {},
                  ).length === 0 ? (
                    <p className="text-xs text-[#9693A7]">
                      No personal API keys stored.
                    </p>
                  ) : (
                    Object.entries(
                      settingsQuery.data?.configured_api_keys ?? {},
                    ).map(([prov, masked]) => (
                      <div
                        key={prov}
                        className="flex items-center justify-between rounded-lg border border-[#29263A] bg-[#10101A] px-3 py-2 text-xs"
                      >
                        <span className="font-mono text-[#F5F3FF]">
                          {prov}: <span className="text-[#C084FC]">{masked}</span>
                        </span>
                        <NeonButton
                          size="sm"
                          variant="ghost"
                          aria-label={`Remove ${prov} key`}
                          onClick={() =>
                            settingsMutation.mutate({ api_keys: { [prov]: "" } })
                          }
                        >
                          <Trash2 className="h-3.5 w-3.5 text-[#F87171]" />
                        </NeonButton>
                      </div>
                    ))
                  )}
                </div>
              </div>
            </GlassCard>
          </div>
        )
      ) : null}

      {activeTab === "appearance" ? (
        <GlassCard>
          <div className="mb-4 flex items-center gap-2 text-sm font-semibold text-[#F5F3FF]">
            <Sliders className="h-4 w-4 text-[#C084FC]" />
            Theme & Privacy Preferences
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <Select
              label="Cyberpunk Accent Intensity"
              value={accentIntensity}
              onChange={(e) => setAccentIntensity(e.target.value)}
              options={[
                { label: "Subtle", value: "subtle" },
                { label: "Balanced", value: "balanced" },
                { label: "High Voltage", value: "high" },
              ]}
            />
            <div className="space-y-3 pt-2">
              <label className="flex items-center gap-2.5 text-sm text-[#F5F3FF]">
                <input
                  type="checkbox"
                  checked={glassmorphism}
                  onChange={(e) => setGlassmorphism(e.target.checked)}
                  className="accent-[#A855F7]"
                />
                Enable glassmorphism backdrop blur
              </label>
              <label className="flex items-center gap-2.5 text-sm text-[#F5F3FF]">
                <input
                  type="checkbox"
                  checked={aiIncludeNotes}
                  onChange={(e) => setAiIncludeNotes(e.target.checked)}
                  className="accent-[#A855F7]"
                />
                Allow NEXUS AI RAG over Neural Memory notes
              </label>
              <label className="flex items-center gap-2.5 text-sm text-[#F5F3FF]">
                <input
                  type="checkbox"
                  checked={aiIncludeVault}
                  onChange={(e) => setAiIncludeVault(e.target.checked)}
                  className="accent-[#A855F7]"
                />
                Allow NEXUS AI RAG over Data Vault documents
              </label>
            </div>
          </div>
          <NeonButton
            className="mt-5"
            isLoading={settingsMutation.isPending}
            onClick={() =>
              settingsMutation.mutate({
                theme_prefs: {
                  accent_intensity: accentIntensity,
                  glassmorphism,
                },
                privacy_prefs: {
                  ai_include_notes: aiIncludeNotes,
                  ai_include_vault: aiIncludeVault,
                },
              })
            }
          >
            Save Preferences
          </NeonButton>
        </GlassCard>
      ) : null}

      {activeTab === "sessions" ? (
        <GlassCard>
          <div className="mb-4 flex items-center justify-between gap-4">
            <div>
              <h3 className="text-sm font-semibold text-[#F5F3FF]">
                Active & Recent Sessions
              </h3>
              <p className="text-xs text-[#9693A7]">
                Revoke compromised or unused device sessions immediately.
              </p>
            </div>
            <NeonButton
              variant="danger"
              size="sm"
              isLoading={revokeOthersMutation.isPending}
              onClick={() => revokeOthersMutation.mutate()}
            >
              Revoke Other Sessions
            </NeonButton>
          </div>

          {sessionsQuery.isLoading ? (
            <LoadingSkeleton lines={3} />
          ) : sessionsQuery.isError ? (
            <ErrorPanel
              message="Could not fetch active sessions."
              onRetry={() => sessionsQuery.refetch()}
            />
          ) : (
            <div className="space-y-2.5">
              {(sessionsQuery.data ?? []).map((sess) => (
                <div
                  key={sess.id}
                  className="flex flex-col justify-between gap-3 rounded-xl border border-[#29263A] bg-[#10101A] p-3 sm:flex-row sm:items-center"
                >
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-medium text-[#F5F3FF]">
                        {sess.user_agent || "API Client"}
                      </span>
                      {sess.is_current ? (
                        <StatusBadge tone="purple">CURRENT</StatusBadge>
                      ) : null}
                      {sess.revoked_at ? (
                        <StatusBadge tone="danger">REVOKED</StatusBadge>
                      ) : (
                        <StatusBadge tone="success">ACTIVE</StatusBadge>
                      )}
                    </div>
                    <p className="mt-1 font-mono text-xs text-[#9693A7]">
                      IP: {sess.ip_address || "unknown"} • Created{" "}
                      {new Date(sess.created_at).toLocaleString()}
                    </p>
                  </div>
                  {!sess.revoked_at && !sess.is_current ? (
                    <NeonButton
                      size="sm"
                      variant="secondary"
                      onClick={() => revokeSessionMutation.mutate(sess.id)}
                    >
                      Revoke
                    </NeonButton>
                  ) : null}
                </div>
              ))}
            </div>
          )}
        </GlassCard>
      ) : null}
    </div>
  );
}
