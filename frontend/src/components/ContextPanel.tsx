import { useTranslation } from "react-i18next";
import { useQuery } from "@tanstack/react-query";
import { api, AppSettings, SessionInfo } from "@/api/client";
import { useAppStore } from "@/store/appStore";

export function ContextPanel() {
  const { t, i18n } = useTranslation();
  const { contextDoctype, contextReport, language } = useAppStore();

  const { data: session } = useQuery({
    queryKey: ["session"],
    queryFn: async () => (await api.get<SessionInfo>("/api/session")).data,
  });

  const { data: settings } = useQuery({
    queryKey: ["settings"],
    queryFn: async () => (await api.get<AppSettings>("/api/settings")).data,
  });

  const isRtl = (language || i18n.language) === "ar";
  const site = session?.connection?.site_name || t("context.none");
  const provider = settings ? `${settings.ai.provider} / ${settings.ai.model}` : t("context.none");
  const details = [
    [t("context.site"), site],
    [t("context.doctype"), contextDoctype || t("context.none")],
    [t("context.report"), contextReport || t("context.none")],
    [t("context.provider"), provider],
  ];

  return (
    <div
      className={`pointer-events-none absolute top-4 z-40 ${
        isRtl ? "left-4" : "right-4"
      }`}
    >
      <div className="pointer-events-auto group relative">
        <div className="flex max-w-[17rem] items-center gap-2 rounded-full border border-border bg-surface-light/90 px-3 py-2 text-xs text-slate-300 shadow-xl shadow-black/25 backdrop-blur-xl">
          <span className="h-2 w-2 rounded-full bg-emerald-400 shadow-[0_0_0_4px_rgba(16,185,129,0.12)]" />
          <span className="font-medium text-slate-100">{site}</span>
          <span className="text-slate-600">|</span>
          <span className="truncate ltr-mono text-slate-400">{settings?.ai.provider || "AI"}</span>
        </div>

        <div
          className={`invisible absolute top-11 w-72 rounded-2xl border border-border bg-surface-light/95 p-3 opacity-0 shadow-2xl shadow-black/35 backdrop-blur-xl transition group-hover:visible group-hover:opacity-100 ${
            isRtl ? "left-0" : "right-0"
          }`}
        >
          <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
            {t("context.title")}
          </p>
          <div className="space-y-2">
            {details.map(([label, value]) => (
              <div key={label} className="rounded-xl bg-surface/70 px-3 py-2 ring-1 ring-border/70">
                <p className="text-[10px] font-medium uppercase tracking-wide text-slate-500">
                  {label}
                </p>
                <p className="mt-0.5 truncate text-xs text-slate-100">{value}</p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
