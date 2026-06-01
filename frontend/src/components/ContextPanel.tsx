import { useTranslation } from "react-i18next";
import { useQuery } from "@tanstack/react-query";
import { api, AppSettings, SessionInfo } from "@/api/client";
import { useAppStore } from "@/store/appStore";

export function ContextPanel() {
  const { t } = useTranslation();
  const { contextDoctype, contextReport } = useAppStore();

  const { data: session } = useQuery({
    queryKey: ["session"],
    queryFn: async () => (await api.get<SessionInfo>("/api/session")).data,
  });

  const { data: settings } = useQuery({
    queryKey: ["settings"],
    queryFn: async () => (await api.get<AppSettings>("/api/settings")).data,
  });

  const row = (label: string, value: string) => (
    <div className="mb-3">
      <p className="text-xs text-gray-500">{label}</p>
      <p className="text-sm truncate">{value || t("context.none")}</p>
    </div>
  );

  return (
    <aside className="w-56 border-s border-gray-800 bg-surface-light p-4">
      <h2 className="text-sm font-semibold mb-4">{t("context.title")}</h2>
      {row(t("context.site"), session?.connection?.site_name || "")}
      {row(t("context.doctype"), contextDoctype || "")}
      {row(t("context.report"), contextReport || "")}
      {row(
        t("context.provider"),
        settings ? `${settings.ai.provider} / ${settings.ai.model}` : ""
      )}
    </aside>
  );
}
