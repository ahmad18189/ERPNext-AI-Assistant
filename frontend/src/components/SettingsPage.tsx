import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import i18n from "@/i18n";
import { api, AppSettings, ProviderInfo } from "@/api/client";
import { useAppStore } from "@/store/appStore";

export function SettingsPage() {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const { language, setLanguage } = useAppStore();

  const { data: settings } = useQuery({
    queryKey: ["settings"],
    queryFn: async () => (await api.get<AppSettings>("/api/settings")).data,
  });

  const { data: session } = useQuery({
    queryKey: ["session"],
    queryFn: async () => (await api.get("/api/session")).data,
  });

  const [local, setLocal] = useState<AppSettings | null>(null);
  const [providerTest, setProviderTest] = useState<{
    success: boolean;
    message: string;
  } | null>(null);

  const { data: providers = [] } = useQuery({
    queryKey: ["providers"],
    queryFn: async () => (await api.get<ProviderInfo[]>("/api/providers")).data,
  });

  useEffect(() => {
    if (settings) setLocal(settings);
  }, [settings]);

  const save = useMutation({
    mutationFn: (body: Partial<AppSettings>) => api.patch("/api/settings", body),
    onSuccess: () => qc.invalidateQueries(),
  });

  const testProvider = useMutation({
    mutationFn: async () => (await api.post("/api/providers/test", { ai: local?.ai })).data,
    onSuccess: (data) =>
      setProviderTest({
        success: true,
        message: `${t("settings.providerReady")}: ${data.reply || "OK"}`,
      }),
    onError: (error: any) =>
      setProviderTest({
        success: false,
        message: `${t("settings.providerFailed")}: ${
          error?.response?.data?.detail || error.message
        }`,
      }),
  });

  if (!local) return <main className="flex-1 p-6">{t("common.loading")}</main>;

  const updateAI = (key: string, value: string | number) => {
    setLocal({ ...local, ai: { ...local.ai, [key]: value } });
  };

  const selectedProvider = providers.find((p) => p.id === local.ai.provider);
  const selectedModels = selectedProvider?.models || [];

  const handleLanguage = (lang: string) => {
    setLanguage(lang);
    i18n.changeLanguage(lang);
    save.mutate({ language: lang });
  };

  return (
    <main className="flex-1 overflow-y-auto p-6 max-w-xl">
      <h2 className="text-xl font-bold mb-6">{t("settings.title")}</h2>

      <section className="mb-6">
        <label className="block text-sm text-gray-400 mb-2">{t("settings.language")}</label>
        <select
          value={language}
          onChange={(e) => handleLanguage(e.target.value)}
          className="w-full rounded border border-gray-700 bg-surface px-3 py-2"
        >
          <option value="en">English</option>
          <option value="ar">العربية</option>
        </select>
      </section>

      <section className="mb-6 space-y-3">
        <label className="block text-sm text-gray-400">{t("settings.provider")}</label>
        <select
          value={local.ai.provider}
          onChange={(e) => {
            const providerId = e.target.value;
            const provider = providers.find((p) => p.id === providerId);
            setLocal({
              ...local,
              ai: {
                ...local.ai,
                provider: providerId,
                model: provider?.models?.[0] || local.ai.model,
              },
            });
            setProviderTest(null);
          }}
          className="w-full rounded border border-gray-700 bg-surface px-3 py-2"
        >
          {providers.map((provider) => (
            <option key={provider.id} value={provider.id}>
              {provider.name}
            </option>
          ))}
        </select>

        <label className="block text-xs text-gray-500">{t("settings.model")}</label>
        {selectedModels.length > 0 ? (
          <select
            value={local.ai.model}
            onChange={(e) => updateAI("model", e.target.value)}
            className="w-full rounded border border-gray-700 bg-surface px-3 py-2 ltr-mono text-sm"
          >
            {selectedModels.map((model) => (
              <option key={model} value={model}>
                {model}
              </option>
            ))}
          </select>
        ) : (
          <input
            value={local.ai.model}
            onChange={(e) => updateAI("model", e.target.value)}
            placeholder={t("settings.model")}
            className="w-full rounded border border-gray-700 bg-surface px-3 py-2 ltr-mono text-sm"
          />
        )}

        {local.ai.provider === "ollama" && (
          <input
            value={local.ai.ollama_base_url || "http://127.0.0.1:11434"}
            onChange={(e) => updateAI("ollama_base_url", e.target.value)}
            placeholder={t("settings.ollamaUrl")}
            className="w-full rounded border border-gray-700 bg-surface px-3 py-2 ltr-mono text-sm"
          />
        )}

        {(local.ai.provider === "openai" || local.ai.provider === "openrouter") && (
          <div className="space-y-3">
            <input
              value={local.ai.openai_base_url || ""}
              onChange={(e) => updateAI("openai_base_url", e.target.value)}
              placeholder={t("settings.apiBaseUrl")}
              className="w-full rounded border border-gray-700 bg-surface px-3 py-2 ltr-mono text-sm"
            />
            <input
              type="password"
              value={local.ai.openai_api_key || ""}
              onChange={(e) => updateAI("openai_api_key", e.target.value)}
              placeholder={t("settings.apiKey")}
              className="w-full rounded border border-gray-700 bg-surface px-3 py-2 ltr-mono text-sm"
            />
          </div>
        )}

        <div>
          <div className="mb-1 flex items-center justify-between text-xs text-gray-500">
            <label>{t("settings.temperature")}</label>
            <span className="rounded bg-surface-card px-2 py-0.5 text-gray-200">
              {local.ai.temperature.toFixed(1)}
            </span>
          </div>
          <input
            type="range"
            min={0}
            max={1}
            step={0.1}
            value={local.ai.temperature}
            onChange={(e) => updateAI("temperature", parseFloat(e.target.value))}
            className="w-full"
          />
        </div>
        <input
          type="number"
          value={local.ai.max_tokens}
          onChange={(e) => updateAI("max_tokens", parseInt(e.target.value, 10))}
          className="w-full rounded border border-gray-700 bg-surface px-3 py-2"
        />

        {providerTest && (
          <div
            className={`rounded p-3 text-sm ${
              providerTest.success
                ? "bg-green-900/40 text-green-300"
                : "bg-red-900/40 text-red-300"
            }`}
          >
            {providerTest.message}
          </div>
        )}

        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => testProvider.mutate()}
            disabled={testProvider.isPending}
            className="flex-1 rounded border border-gray-600 py-2 text-sm hover:bg-surface-card"
          >
            {t("settings.testProvider")}
          </button>
          <button
            type="button"
            onClick={() => save.mutate(local)}
            className="flex-1 rounded bg-accent py-2 text-sm font-medium"
          >
            {t("settings.saveProvider")}
          </button>
        </div>
      </section>

      <section className="mb-6">
        <label className="flex items-center gap-2">
          <input
            type="checkbox"
            checked={!local.permissions.read_only && local.permissions.write_mode_enabled}
            disabled={!session?.write_mode_available}
            onChange={(e) =>
              setLocal({
                ...local,
                permissions: {
                  read_only: !e.target.checked,
                  write_mode_enabled: e.target.checked,
                },
              })
            }
          />
          <span>{t("settings.writeMode")}</span>
        </label>
        <p className="text-xs text-gray-500 mt-1">{t("settings.writeModeHint")}</p>
      </section>

      <button
        type="button"
        onClick={() => save.mutate(local)}
        className="rounded bg-accent px-6 py-2 text-sm font-medium"
      >
        {t("common.save")}
      </button>
    </main>
  );
}
