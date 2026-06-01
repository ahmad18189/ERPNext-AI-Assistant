import { useTranslation } from "react-i18next";

export type SyncStatus = "idle" | "saving" | "testing" | "activating" | "fetching" | "success" | "failed";

export interface SyncResult {
  counts?: Record<string, number>;
  synced_at?: string;
  message?: string;
}

interface Props {
  open: boolean;
  status: SyncStatus;
  result?: SyncResult | null;
  error?: string | null;
  onClose: () => void;
  onContinue?: () => void;
}

const steps: SyncStatus[] = ["saving", "testing", "activating", "fetching"];

export function SyncStatusDialog({ open, status, result, error, onClose, onContinue }: Props) {
  const { t } = useTranslation();

  if (!open) return null;

  const activeIndex = steps.indexOf(status);
  const isBusy = steps.includes(status);
  const counts = result?.counts || {};
  const countEntries = Object.entries(counts).filter(([, value]) => typeof value === "number");

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
      <div className="w-full max-w-lg rounded-2xl border border-border bg-surface-light/95 p-6 shadow-2xl shadow-black/50">
        <div className="flex items-center gap-3">
          {isBusy && (
            <div className="h-5 w-5 animate-spin rounded-full border-2 border-accent-muted border-t-transparent" />
          )}
          <h2 className="text-lg font-semibold text-slate-50">{t("sync.title")}</h2>
        </div>

        <div className="mt-5 space-y-3">
          {steps.map((step, index) => {
            const done = status === "success" || activeIndex > index;
            const active = status === step;
            return (
              <div key={step} className="flex items-start gap-3 text-sm">
                <span
                  className={`mt-0.5 flex h-5 w-5 items-center justify-center rounded-full text-xs ${
                    done
                      ? "bg-emerald-500 text-white"
                      : active
                        ? "bg-accent text-white"
                        : "bg-surface-card text-slate-300"
                  }`}
                >
                  {done ? "✓" : index + 1}
                </span>
                <div>
                  <p className={active ? "text-white" : "text-slate-300"}>{t(`sync.${step}`)}</p>
                  {step === "fetching" && active && (
                    <p className="mt-1 text-xs text-slate-500">{t("sync.fetchingHint")}</p>
                  )}
                </div>
              </div>
            );
          })}
        </div>

        {status === "success" && (
          <div className="mt-5 rounded-xl border border-emerald-400/20 bg-emerald-500/10 p-4 text-sm text-emerald-200">
            <p className="font-medium">{t("sync.success")}</p>
            {countEntries.length > 0 && (
              <div className="mt-3">
                <p className="mb-2 text-emerald-300">{t("sync.counts")}</p>
                <div className="grid grid-cols-2 gap-2">
                  {countEntries.map(([key, value]) => (
                    <div key={key} className="rounded-lg border border-border/70 bg-black/20 px-3 py-2">
                      <p className="text-xs text-slate-400">{t(`sync.${key}`, key)}</p>
                      <p className="text-lg font-semibold">{value}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {status === "failed" && (
          <div className="mt-5 rounded-xl border border-red-400/20 bg-red-500/10 p-4 text-sm text-red-200">
            <p className="font-medium">{t("sync.failed")}</p>
            <p className="mt-1 whitespace-pre-wrap">{error || result?.message}</p>
          </div>
        )}

        <div className="mt-6 flex justify-end gap-2">
          {!isBusy && (
            <button
              type="button"
              onClick={onClose}
              className="rounded-xl border border-border px-4 py-2 text-sm text-slate-200 hover:border-accent/50 hover:bg-surface-card"
            >
              {t("sync.close")}
            </button>
          )}
          {status === "success" && onContinue && (
            <button
              type="button"
              onClick={onContinue}
              className="rounded-xl bg-accent px-4 py-2 text-sm font-semibold text-white hover:bg-accent-hover"
            >
              {t("sync.goToChat")}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
