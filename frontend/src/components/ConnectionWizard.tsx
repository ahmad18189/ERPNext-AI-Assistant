import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/api/client";
import { useAppStore } from "@/store/appStore";
import { SyncResult, SyncStatus, SyncStatusDialog } from "./SyncStatusDialog";

export function ConnectionWizard() {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const setView = useAppStore((s) => s.setView);

  const [form, setForm] = useState({
    site_name: "",
    site_url: "",
    api_key: "",
    api_secret: "",
  });
  const [testResult, setTestResult] = useState<{
    success: boolean;
    message: string;
  } | null>(null);
  const [syncDialogOpen, setSyncDialogOpen] = useState(false);
  const [syncStatus, setSyncStatus] = useState<SyncStatus>("idle");
  const [syncResult, setSyncResult] = useState<SyncResult | null>(null);
  const [syncError, setSyncError] = useState<string | null>(null);

  const test = useMutation({
    mutationFn: async () =>
      (
        await api.post("/api/connections/test", {
          site_url: form.site_url,
          api_key: form.api_key,
          api_secret: form.api_secret,
        })
      ).data,
    onSuccess: (data) => setTestResult({ success: data.success, message: data.message }),
    onError: (e: Error) => setTestResult({ success: false, message: e.message }),
  });

  const save = useMutation({
    mutationFn: async () => {
      setSyncDialogOpen(true);
      setSyncResult(null);
      setSyncError(null);
      setSyncStatus("saving");
      const conn = (await api.post("/api/connections", form)).data;
      setSyncStatus("testing");
      await api.post(`/api/connections/${conn.id}/test`);
      setSyncStatus("activating");
      await api.post(`/api/session/activate/${conn.id}`);
      setSyncStatus("fetching");
      const sync = (await api.post(`/api/connections/${conn.id}/sync`)).data;
      return { conn, sync };
    },
    onSuccess: ({ sync }) => {
      setSyncResult(sync);
      setSyncStatus("success");
      qc.invalidateQueries();
    },
    onError: (error: any) => {
      setSyncError(error?.response?.data?.detail || error.message || String(error));
      setSyncStatus("failed");
    },
  });

  const field = (key: keyof typeof form, label: string, type = "text") => (
    <label className="mb-4 block">
      <span className="text-sm font-medium text-slate-400">{label}</span>
      <input
        type={type}
        value={form[key]}
        onChange={(e) => setForm({ ...form, [key]: e.target.value })}
        className="ltr-mono mt-1 w-full rounded-xl border border-border bg-surface px-3 py-2.5 text-sm text-slate-100"
      />
    </label>
  );

  return (
    <div className="flex flex-1 items-center justify-center p-8">
      <SyncStatusDialog
        open={syncDialogOpen}
        status={syncStatus}
        result={syncResult}
        error={syncError}
        onClose={() => setSyncDialogOpen(false)}
        onContinue={() => {
          setSyncDialogOpen(false);
          setView("chat");
        }}
      />
      <div className="w-full max-w-md rounded-2xl border border-border bg-surface-light/90 p-8 shadow-2xl shadow-black/30 backdrop-blur">
        <h2 className="mb-1 text-xl font-semibold tracking-tight text-slate-50">{t("wizard.title")}</h2>
        <p className="mb-6 text-sm text-slate-400">{t("wizard.subtitle")}</p>
        {field("site_name", t("wizard.siteName"))}
        {field("site_url", t("wizard.siteUrl"))}
        {field("api_key", t("wizard.apiKey"))}
        {field("api_secret", t("wizard.apiSecret"), "password")}
        {testResult && (
          <div
            className={`mb-4 rounded p-3 text-sm ${
              testResult.success ? "border border-emerald-400/20 bg-emerald-500/10 text-emerald-200" : "border border-red-400/20 bg-red-500/10 text-red-200"
            }`}
          >
            {testResult.success ? t("wizard.success") : t("wizard.failure")}: {testResult.message}
          </div>
        )}
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => test.mutate()}
            disabled={test.isPending}
            className="flex-1 rounded-xl border border-border py-2.5 text-sm font-medium text-slate-200 hover:border-accent/50 hover:bg-surface-card"
          >
            {test.isPending ? t("wizard.testing") : t("wizard.test")}
          </button>
          <button
            type="button"
            onClick={() => save.mutate()}
            disabled={save.isPending || !form.site_url}
            className="flex-1 rounded-xl bg-accent py-2.5 text-sm font-semibold text-white hover:bg-accent-hover disabled:cursor-not-allowed disabled:opacity-50"
          >
            {t("wizard.save")}
          </button>
        </div>
      </div>
    </div>
  );
}
