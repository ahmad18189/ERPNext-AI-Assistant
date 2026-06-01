import { useState, useRef, useEffect } from "react";
import { useTranslation } from "react-i18next";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, SessionInfo } from "@/api/client";
import { useAppStore } from "@/store/appStore";

export function ProfileMenu() {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  const qc = useQueryClient();
  const resetForLogout = useAppStore((s) => s.resetForLogout);
  const language = useAppStore((s) => s.language);

  const { data: session } = useQuery({
    queryKey: ["session"],
    queryFn: async () => (await api.get<SessionInfo>("/api/session")).data,
  });

  const logout = useMutation({
    mutationFn: () => api.post("/api/session/logout"),
    onSuccess: () => {
      qc.clear();
      resetForLogout();
      setOpen(false);
      window.location.reload();
    },
  });

  useEffect(() => {
    const handler = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", handler);
    return () => document.removeEventListener("mousedown", handler);
  }, []);

  const conn = session?.connection;
  const initials = (conn?.erp_full_name || conn?.erp_user || "?").slice(0, 2).toUpperCase();
  const isRtl = language === "ar";

  return (
    <div className="relative flex-shrink-0" ref={ref}>
      <button
        type="button"
        onClick={() => setOpen(!open)}
        className="flex h-10 w-10 items-center justify-center rounded-full border border-white/10 bg-gradient-to-br from-accent to-accent-soft text-sm font-bold text-white shadow-lg shadow-black/40 hover:border-accent-muted/60 hover:shadow-accent/20"
        title={t("profile.title")}
      >
        {initials}
      </button>
      {open && (
        <div
          className={`absolute top-12 z-50 max-h-[min(34rem,calc(100vh-5rem))] w-64 overflow-hidden rounded-2xl border border-border bg-surface-light/98 shadow-2xl shadow-black/40 backdrop-blur-xl ${
            isRtl ? "left-0" : "right-0"
          }`}
        >
          <div className="border-b border-border bg-gradient-to-r from-accent/18 to-transparent p-4">
            <div className="flex items-center gap-3">
              <div className="flex h-11 w-11 items-center justify-center rounded-full bg-accent/20 text-sm font-bold text-accent-muted ring-1 ring-accent/30">
                {initials}
              </div>
              <div className="min-w-0">
                <h3 className="truncate text-sm font-semibold text-slate-100">{t("profile.title")}</h3>
                <p className="truncate text-xs text-slate-400">{conn?.erp_full_name || conn?.erp_user || t("context.none")}</p>
              </div>
            </div>
          </div>
          <div className="max-h-[calc(100vh-13rem)] overflow-y-auto">
          {conn ? (
            <dl className="space-y-3 p-3 text-sm">
              <div className="rounded-xl bg-surface/70 p-3 ring-1 ring-border/70">
                <dt className="text-xs uppercase tracking-wide text-slate-500">{t("profile.user")}</dt>
                <dd className="mt-1 break-words font-medium text-slate-100">{conn.erp_full_name || conn.erp_user}</dd>
              </div>
              <div className="rounded-xl bg-surface/70 p-3 ring-1 ring-border/70">
                <dt className="text-xs uppercase tracking-wide text-slate-500">{t("profile.site")}</dt>
                <dd className="mt-1 break-words font-medium text-slate-100">{conn.site_name}</dd>
                <dd className="ltr-mono mt-1 break-all text-xs text-slate-500">{conn.site_url}</dd>
              </div>
              <div className="rounded-xl bg-surface/70 p-3 ring-1 ring-border/70">
                <dt className="text-xs uppercase tracking-wide text-slate-500">{t("profile.permissions")}</dt>
                <dd className="mt-2 inline-flex max-w-full rounded-full border border-emerald-400/20 bg-emerald-400/10 px-2.5 py-1 text-xs font-medium text-emerald-300">
                  {session?.write_mode_enabled
                    ? "Write"
                    : t("settings.readOnly")}
                  {conn.is_administrator && " (Admin)"}
                </dd>
              </div>
              <div className="rounded-xl bg-surface/70 p-3 ring-1 ring-border/70">
                <dt className="text-xs uppercase tracking-wide text-slate-500">{t("profile.lastSync")}</dt>
                <dd className="mt-1 text-xs text-slate-300">{conn.last_sync_at || t("context.none")}</dd>
              </div>
            </dl>
          ) : (
            <p className="p-4 text-sm text-slate-400">{t("context.none")}</p>
          )}
          </div>
          <div className="border-t border-border p-4">
            <button
              type="button"
              onClick={() => logout.mutate()}
              className="w-full rounded-xl border border-red-400/20 bg-red-500/12 py-2.5 text-sm font-medium text-red-200 hover:bg-red-500/20"
            >
              {t("profile.logout")}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
