import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import type { Components } from "react-markdown";
import { api, ChartPayload, Message } from "@/api/client";
import { useAppStore } from "@/store/appStore";
import { ChartRenderer } from "./ChartRenderer";

interface ChatDetail {
  id: number;
  title: string;
  messages: Message[];
}

const markdownComponents: Components = {
  table: ({ children }) => (
    <div className="my-3 overflow-x-auto rounded-lg border border-gray-700">
      <table>{children}</table>
    </div>
  ),
  thead: ({ children }) => <thead>{children}</thead>,
  tbody: ({ children }) => <tbody>{children}</tbody>,
  tr: ({ children }) => <tr>{children}</tr>,
  th: ({ children }) => <th>{children}</th>,
  td: ({ children }) => <td>{children}</td>,
};

function TechnicalDetails({ queries }: { queries?: Record<string, unknown>[] }) {
  if (!queries?.length) return null;

  return (
    <details className="mt-4 rounded-xl border border-border bg-surface/70 p-3 text-xs text-slate-300">
      <summary className="cursor-pointer select-none font-medium text-slate-200">
        Technical details
      </summary>
      <pre className="ltr-mono mt-3 max-h-64 overflow-auto whitespace-pre-wrap rounded-lg border border-border/70 bg-black/20 p-3 text-slate-400">
        {JSON.stringify(queries, null, 2)}
      </pre>
    </details>
  );
}

const FIELD_LABELS: Record<string, string> = {
  name: "ID",
  project_name: "Project",
  status: "Status",
  company: "Company",
  customer: "Customer",
  customer_name: "Customer",
  supplier: "Supplier",
  supplier_name: "Supplier",
  posting_date: "Date",
  creation: "Created",
  modified: "Last updated",
  expected_start_date: "Start date",
  expected_end_date: "End date",
  percent_complete: "Progress",
  grand_total: "Total",
  outstanding_amount: "Outstanding",
  currency: "Currency",
  employee: "Employee ID",
  employee_name: "Employee",
  gross_pay: "Gross Salary",
  net_pay: "Net Salary",
  rounded_total: "Net Salary",
  total_deduction: "Deductions",
  start_date: "Period start",
  end_date: "Period end",
  base: "Base salary",
  salary_structure: "Salary structure",
  from_date: "Effective from",
};

const HIDDEN_FIELDS = [
  "owner",
  "modified_by",
  "naming_series",
  "send_daily_task_summary",
  "percent_complete_method",
  "is_active",
  "project_type",
  "priority",
];

const HIDDEN_SECTIONS = ["custom_project_file", "users"];

function businessFriendlyContent(content: string) {
  const lines = content.split("\n");
  const output: string[] = [];
  let skipTechnicalBlock = false;
  let skipSection = false;

  for (const line of lines) {
    if (line.trim().startsWith("_Query used:_")) {
      skipTechnicalBlock = true;
      continue;
    }
    if (skipTechnicalBlock) continue;

    const sectionMatch = line.match(/^\*\*(.+)\*\*:/);
    if (sectionMatch) {
      const sectionName = sectionMatch[1].trim();
      skipSection = HIDDEN_SECTIONS.includes(sectionName);
      if (skipSection) continue;
    }
    if (skipSection) {
      if (line.startsWith("### ")) skipSection = false;
      else continue;
    }

    const fieldMatch = line.match(/^- \*\*([^*]+)\*\*: `?([^`]*)`?/);
    if (fieldMatch) {
      const field = fieldMatch[1].trim();
      if (HIDDEN_FIELDS.includes(field)) continue;
      const label = FIELD_LABELS[field] ?? field.replace(/_/g, " ");
      output.push(line.replace(`**${field}**`, `**${label}**`));
      continue;
    }

    output.push(line);
  }

  return output.join("\n").trim();
}

export function ChatWindow() {
  const { t, i18n } = useTranslation();
  const activeChatId = useAppStore((s) => s.activeChatId);
  const language = useAppStore((s) => s.language);
  const [input, setInput] = useState("");
  const bottomRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const qc = useQueryClient();

  const { data: chat, isLoading } = useQuery({
    queryKey: ["chat", activeChatId],
    queryFn: async () =>
      activeChatId
        ? (await api.get<ChatDetail>(`/api/chats/${activeChatId}`)).data
        : null,
    enabled: !!activeChatId,
  });

  const send = useMutation({
    mutationFn: async (message: string) =>
      (
        await api.post(`/api/chats/${activeChatId}/run`, {
          message,
          language: language || i18n.language,
        })
      ).data,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["chat", activeChatId] });
      qc.invalidateQueries({ queryKey: ["chats"] });
      setInput("");
    },
  });

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [chat?.messages, send.isPending]);

  useEffect(() => {
    const textarea = inputRef.current;
    if (!textarea) return;
    textarea.style.height = "auto";
    textarea.style.height = `${Math.min(textarea.scrollHeight, 180)}px`;
  }, [input]);

  if (!activeChatId) {
    return (
      <main className="flex flex-1 items-center justify-center text-gray-500">
        {t("chat.empty")}
      </main>
    );
  }

  return (
    <main className="flex flex-1 flex-col">
      <div className="flex-1 space-y-5 overflow-y-auto p-5">
        {isLoading && <p>{t("common.loading")}</p>}
        {chat?.messages.map((m) => (
          <div
            key={m.id}
            className={`max-w-3xl rounded-2xl border px-5 py-4 shadow-lg shadow-black/10 ${
              m.role === "user"
                ? "ms-auto border-accent/20 bg-accent/12 text-slate-100"
                : "me-auto border-border bg-surface-card/95 text-slate-100"
            }`}
          >
            <ReactMarkdown
              className="chat-markdown prose prose-invert prose-sm max-w-none"
              remarkPlugins={[remarkGfm]}
              components={markdownComponents}
            >
              {m.role === "assistant" ? businessFriendlyContent(m.content) : m.content}
            </ReactMarkdown>
            {m.charts?.map((c, i) => (
              <div key={i} className="mt-4">
                <ChartRenderer chart={c as ChartPayload} />
              </div>
            ))}
            {m.role === "assistant" && <TechnicalDetails queries={m.queries} />}
          </div>
        ))}
        {send.isPending && (
          <div className="me-auto inline-flex items-center gap-2 rounded-full border border-border bg-surface-card px-4 py-2 text-sm text-slate-400">
            <span className="h-2 w-2 animate-pulse rounded-full bg-accent-muted" />
            {t("chat.thinking")}
          </div>
        )}
        <div ref={bottomRef} />
      </div>
      <form
        className="flex items-end gap-3 border-t border-border bg-surface-light/80 p-4 backdrop-blur"
        onSubmit={(e) => {
          e.preventDefault();
          if (input.trim()) send.mutate(input.trim());
        }}
      >
        <textarea
          ref={inputRef}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              if (input.trim() && !send.isPending) send.mutate(input.trim());
            }
          }}
          placeholder={t("chat.placeholder")}
          rows={1}
          className="max-h-44 min-h-[46px] flex-1 resize-none overflow-y-auto rounded-2xl border border-border bg-surface px-4 py-2.5 text-sm leading-6 text-slate-100 placeholder:text-slate-500"
          disabled={send.isPending}
        />
        <button
          type="submit"
          disabled={send.isPending || !input.trim()}
          className="rounded-2xl bg-accent px-7 py-3 text-sm font-semibold text-white shadow-lg shadow-blue-950/30 hover:bg-accent-hover disabled:cursor-not-allowed disabled:opacity-50"
        >
          {t("chat.send")}
        </button>
      </form>
    </main>
  );
}
