import { useTranslation } from "react-i18next";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/api/client";

interface Props {
  actionId: number;
  summary: string;
  onClose: () => void;
}

export function WriteApprovalModal({ actionId, summary, onClose }: Props) {
  const { t } = useTranslation();
  const qc = useQueryClient();

  const approve = useMutation({
    mutationFn: (approved: boolean) =>
      api.post(`/api/actions/approve/${actionId}`, { approved }),
    onSuccess: () => {
      qc.invalidateQueries();
      onClose();
    },
  });

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
      <div className="w-full max-w-md rounded-lg bg-surface-light p-6 border border-gray-700">
        <h3 className="font-semibold mb-2">{t("actions.confirmWrite")}</h3>
        <p className="text-sm text-gray-300 mb-4 whitespace-pre-wrap">{summary}</p>
        <div className="flex gap-2 justify-end">
          <button
            type="button"
            onClick={() => approve.mutate(false)}
            className="rounded border border-gray-600 px-4 py-2 text-sm"
          >
            {t("actions.reject")}
          </button>
          <button
            type="button"
            onClick={() => approve.mutate(true)}
            className="rounded bg-accent px-4 py-2 text-sm"
          >
            {t("actions.approve")}
          </button>
        </div>
      </div>
    </div>
  );
}
