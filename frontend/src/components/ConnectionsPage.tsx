import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, Connection } from "@/api/client";
import { useAppStore } from "@/store/appStore";
import { SyncResult, SyncStatus, SyncStatusDialog } from "./SyncStatusDialog";

export function ConnectionsPage() {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const setView = useAppStore((s) => s.setView);
  const [syncDialogOpen, setSyncDialogOpen] = useState(false);
  const [syncStatus, setSyncStatus] = useState<SyncStatus>("idle");
  const [syncResult, setSyncResult] = useState<SyncResult | null>(null);
  const [syncError, setSyncError] = useState<string | null>(null);

  const { data: connections = [] } = useQuery({
    queryKey: ["connections"],
    queryFn: async () => (await api.get<Connection[]>("/api/connections")).data,
  });

  const sync = useMutation({
    mutationFn: async (id: number) => {
      setSyncDialogOpen(true);
      setSyncResult(null);
      setSyncError(null);
      setSyncStatus("fetching");
      return (await api.post(`/api/connections/${id}/sync`)).data;
    },
    onSuccess: (data) => {
      setSyncResult(data);
      setSyncStatus("success");
      qc.invalidateQueries();
    },
    onError: (error: any) => {
      setSyncError(error?.response?.data?.detail || error.message || String(error));
      setSyncStatus("failed");
    },
  });

  const activate = useMutation({
    mutationFn: (id: number) => api.post(`/api/session/activate/${id}`),
    onSuccess: () => {
      qc.invalidateQueries();
      setView("chat");
    },
  });

  return (
    <main className="flex-1 overflow-y-auto p-6">
      <SyncStatusDialog
        open={syncDialogOpen}
        status={syncStatus}
        result={syncResult}
        error={syncError}
        onClose={() => setSyncDialogOpen(false)}
      />
      <div className="mb-6 flex items-center justify-between">
        <h2 className="text-xl font-semibold tracking-tight text-slate-50">{t("connections.title")}</h2>
        <button
          type="button"
          onClick={() => setView("wizard")}
          className="rounded-xl bg-accent px-4 py-2.5 text-sm font-semibold text-white shadow-lg shadow-blue-950/30 hover:bg-accent-hover"
        >
          + {t("connections.add")}
        </button>
      </div>
      <div className="space-y-3">
        {connections.map((c) => (
          <div
            key={c.id}
            className="flex items-center justify-between rounded-2xl border border-border bg-surface-light/85 p-4 shadow-lg shadow-black/10"
          >
            <div>
              <p className="font-medium text-slate-100">{c.site_name}</p>
              <p className="ltr-mono text-xs text-slate-500">{c.site_url}</p>
              <p className="mt-1 text-xs text-slate-400">
                {c.erp_user || "—"} ·{" "}
                {c.last_test_success ? "✓" : c.last_test_success === false ? "✗" : "?"}
                {c.last_sync_at && ` · Sync: ${new Date(c.last_sync_at).toLocaleString()}`}
              </p>
            </div>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => sync.mutate(c.id)}
                className="rounded-lg border border-border px-3 py-1.5 text-xs text-slate-200 hover:border-accent/50 hover:bg-surface-card"
              >
                {t("connections.sync")}
              </button>
              <button
                type="button"
                onClick={() => activate.mutate(c.id)}
                className="rounded-lg bg-accent px-3 py-1.5 text-xs font-medium text-white hover:bg-accent-hover"
              >
                {t("connections.activate")}
              </button>
            </div>
          </div>
        ))}
      </div>
    </main>
  );
}
