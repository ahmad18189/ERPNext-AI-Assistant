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
    <label className="block mb-4">
      <span className="text-sm text-gray-400">{label}</span>
      <input
        type={type}
        value={form[key]}
        onChange={(e) => setForm({ ...form, [key]: e.target.value })}
        className="mt-1 w-full rounded border border-gray-700 bg-surface px-3 py-2 ltr-mono text-sm"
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
      <div className="w-full max-w-md rounded-xl border border-gray-800 bg-surface-light p-8">
        <h2 className="text-xl font-bold mb-1">{t("wizard.title")}</h2>
        <p className="text-sm text-gray-400 mb-6">{t("wizard.subtitle")}</p>
        {field("site_name", t("wizard.siteName"))}
        {field("site_url", t("wizard.siteUrl"))}
        {field("api_key", t("wizard.apiKey"))}
        {field("api_secret", t("wizard.apiSecret"), "password")}
        {testResult && (
          <div
            className={`mb-4 rounded p-3 text-sm ${
              testResult.success ? "bg-green-900/40 text-green-300" : "bg-red-900/40 text-red-300"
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
            className="flex-1 rounded border border-gray-600 py-2 text-sm hover:bg-surface-card"
          >
            {test.isPending ? t("wizard.testing") : t("wizard.test")}
          </button>
          <button
            type="button"
            onClick={() => save.mutate()}
            disabled={save.isPending || !form.site_url}
            className="flex-1 rounded bg-accent py-2 text-sm font-medium"
          >
            {t("wizard.save")}
          </button>
        </div>
      </div>
    </div>
  );
}
