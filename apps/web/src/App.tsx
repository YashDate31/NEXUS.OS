import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import { AppShell } from "@/components/layout/AppShell";
import { ModuleShellView } from "@/components/layout/ModuleShellView";
import { OS_MODULES } from "@/core/registry/modules";
import { NexusAiPage } from "@/modules/ai/NexusAiPage";
import { LoginPage } from "@/modules/auth/LoginPage";
import { ProtectedRoute } from "@/modules/auth/ProtectedRoute";
import { RegisterPage } from "@/modules/auth/RegisterPage";
import { CommandCenterPage } from "@/modules/command-center/CommandCenterPage";
import { SettingsPage } from "@/modules/settings/SettingsPage";
import { TasksPage } from "@/modules/tasks/TasksPage";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

const MILESTONE_BY_MODULE: Record<string, string> = {
  "command-center": "M3 // DASHBOARD",
  "nexus-ai": "M5 // AI ENGINE",
  "neural-memory": "M6 // VECTOR GRAPH",
  tasks: "M4 // EXECUTION",
  "data-vault": "M7 // DOCUMENTS",
  "automation-studio": "M8 // WORKFLOWS",
  settings: "M2 // ACCOUNT & KEYS",
};

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />

      <Route element={<ProtectedRoute />}>
        <Route element={<AppShell />}>
          {OS_MODULES.map((mod) => (
            <Route
              key={mod.id}
              path={mod.path}
              element={
                mod.id === "command-center" ? (
                  <CommandCenterPage />
                ) : mod.id === "nexus-ai" ? (
                  <NexusAiPage />
                ) : mod.id === "tasks" ? (
                  <TasksPage />
                ) : mod.id === "settings" ? (
                  <SettingsPage />
                ) : (
                  <ModuleShellView
                    module={mod}
                    milestoneLabel={MILESTONE_BY_MODULE[mod.id] ?? "CORE"}
                  />
                )
              }
            />
          ))}
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;
