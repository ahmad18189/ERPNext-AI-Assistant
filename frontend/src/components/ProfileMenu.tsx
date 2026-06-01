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
  const setView = useAppStore((s) => s.setView);

  const { data: session } = useQuery({
    queryKey: ["session"],
    queryFn: async () => (await api.get<SessionInfo>("/api/session")).data,
  });

  const logout = useMutation({
    mutationFn: () => api.post("/api/session/logout"),
    onSuccess: () => {
      qc.invalidateQueries();
      setView("wizard");
      setOpen(false);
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

  return (
    <div className="relative" ref={ref}>
      <button
        type="button"
        onClick={() => setOpen(!open)}
        className="flex h-9 w-9 items-center justify-center rounded-full bg-accent text-sm font-bold"
        title={t("profile.title")}
      >
        {initials}
      </button>
      {open && (
        <div className="absolute end-0 top-10 z-50 w-72 rounded-lg border border-gray-700 bg-surface-light p-4 shadow-xl">
          <h3 className="font-semibold mb-3">{t("profile.title")}</h3>
          {conn ? (
            <dl className="space-y-2 text-sm">
              <div>
                <dt className="text-gray-400">{t("profile.user")}</dt>
                <dd>{conn.erp_full_name || conn.erp_user}</dd>
              </div>
              <div>
                <dt className="text-gray-400">{t("profile.site")}</dt>
                <dd>{conn.site_name}</dd>
                <dd className="ltr-mono text-xs text-gray-500 truncate">{conn.site_url}</dd>
              </div>
              <div>
                <dt className="text-gray-400">{t("profile.permissions")}</dt>
                <dd>
                  {session?.write_mode_enabled
                    ? "Write"
                    : t("settings.readOnly")}
                  {conn.is_administrator && " (Admin)"}
                </dd>
              </div>
              <div>
                <dt className="text-gray-400">{t("profile.lastSync")}</dt>
                <dd>{conn.last_sync_at || t("context.none")}</dd>
              </div>
            </dl>
          ) : (
            <p className="text-sm text-gray-400">{t("context.none")}</p>
          )}
          <button
            type="button"
            onClick={() => logout.mutate()}
            className="mt-4 w-full rounded bg-red-600/80 py-2 text-sm hover:bg-red-600"
          >
            {t("profile.logout")}
          </button>
        </div>
      )}
    </div>
  );
}
