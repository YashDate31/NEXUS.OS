import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import { AppShell } from "@/components/layout/AppShell";
import { ModuleShellView } from "@/components/layout/ModuleShellView";
import { OS_MODULES } from "@/core/registry/modules";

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
      <Route element={<AppShell />}>
        {OS_MODULES.map((mod) => (
          <Route
            key={mod.id}
            path={mod.path}
            element={
              <ModuleShellView
                module={mod}
                milestoneLabel={MILESTONE_BY_MODULE[mod.id] ?? "CORE"}
              />
            }
          />
        ))}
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
