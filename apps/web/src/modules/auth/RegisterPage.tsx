import { Cpu, UserPlus } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";

import { ErrorPanel } from "@/components/feedback/ErrorPanel";
import { GlassCard } from "@/components/ui/GlassCard";
import { Input } from "@/components/ui/Input";
import { NeonButton } from "@/components/ui/NeonButton";
import { apiRequest, ApiClientError } from "@/core/api/client";
import { useAuthStore } from "@/core/stores/authStore";
import type { AuthTokenResponse } from "@/core/types/api";

/** Registration view for creating a new isolated NEXUS.OS workspace account. */
export function RegisterPage() {
  const navigate = useNavigate();
  const setSession = useAuthStore((s) => s.setSession);

  const [displayName, setDisplayName] = useState("");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setIsSubmitting(true);
    try {
      const tokens = await apiRequest<AuthTokenResponse>("/auth/register", {
        method: "POST",
        skipAuth: true,
        body: {
          display_name: displayName,
          username,
          email,
          password,
        },
      });
      setSession(tokens);
      navigate("/", { replace: true });
    } catch (err) {
      setError(
        err instanceof ApiClientError
          ? err.message
          : "Registration failed. Please try again.",
      );
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="nexus-grid-bg flex min-h-screen items-center justify-center bg-[#08080D] p-4">
      <GlassCard accent className="w-full max-w-md p-8">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-[#A855F7]/40 bg-[#A855F7]/15 text-[#C084FC] shadow-neon">
            <Cpu className="h-5 w-5" />
          </div>
          <div>
            <p className="font-mono text-xs uppercase tracking-[0.2em] text-[#C084FC]">
              NEXUS.OS // PROVISION
            </p>
            <h1 className="text-xl font-semibold text-[#F5F3FF]">
              Create Operator Account
            </h1>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          {error ? (
            <ErrorPanel title="Registration Failed" message={error} />
          ) : null}
          <Input
            label="Display Name"
            value={displayName}
            onChange={(e) => setDisplayName(e.target.value)}
            placeholder="Alice Vance"
            required
          />
          <Input
            label="Username"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            placeholder="alice"
            minLength={3}
            required
          />
          <Input
            label="Email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="alice@nexus.os"
            required
          />
          <Input
            label="Password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Minimum 8 characters"
            minLength={8}
            required
          />
          <NeonButton
            type="submit"
            isLoading={isSubmitting}
            className="w-full"
          >
            <UserPlus className="h-4 w-4" />
            Initialize Workspace
          </NeonButton>
        </form>

        <p className="mt-6 text-center text-xs text-[#9693A7]">
          Already registered?{" "}
          <Link to="/login" className="text-[#C084FC] hover:underline">
            Sign in
          </Link>
        </p>
      </GlassCard>
    </div>
  );
}
