import { useTranslation } from "react-i18next";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import i18n from "@/i18n";
import { api, Chat } from "@/api/client";
import { useAppStore } from "@/store/appStore";
import { ProfileMenu } from "./ProfileMenu";

export function Sidebar() {
  const { t } = useTranslation();
  const { view, setView, activeChatId, setActiveChatId, searchQuery, setSearchQuery, language, setLanguage } =
    useAppStore();
  const qc = useQueryClient();

  const { data: chats = [] } = useQuery({
    queryKey: ["chats", searchQuery],
    queryFn: async () => {
      const params = searchQuery ? { search: searchQuery } : {};
      return (await api.get<Chat[]>("/api/chats", { params })).data;
    },
  });

  const newChat = useMutation({
    mutationFn: async () => (await api.post<Chat>("/api/chats", { title: "New Chat" })).data,
    onSuccess: (chat) => {
      qc.invalidateQueries({ queryKey: ["chats"] });
      setActiveChatId(chat.id);
      setView("chat");
    },
  });

  const deleteChat = useMutation({
    mutationFn: (id: number) => api.delete(`/api/chats/${id}`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["chats"] });
      setActiveChatId(null);
    },
  });

  const saveLanguage = useMutation({
    mutationFn: (lang: string) => api.patch("/api/settings", { language: lang }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["settings"] }),
  });

  const switchLanguage = async () => {
    const nextLanguage = language === "ar" ? "en" : "ar";
    setLanguage(nextLanguage);
    await i18n.changeLanguage(nextLanguage);
    try {
      await saveLanguage.mutateAsync(nextLanguage);
    } finally {
      window.location.reload();
    }
  };

  const navBtn = (id: typeof view, label: string) => (
    <button
      type="button"
      onClick={() => setView(id)}
      className={`w-full rounded-xl px-3 py-2.5 text-start text-sm font-medium ${
        view === id
          ? "border border-accent/30 bg-accent/15 text-white shadow-sm"
          : "text-slate-300 hover:bg-surface-card hover:text-white"
      }`}
    >
      {label}
    </button>
  );

  return (
    <aside className="relative z-30 flex w-72 flex-shrink-0 flex-col border-e border-border bg-surface-light/95 shadow-2xl shadow-black/20 backdrop-blur">
      <div className="relative flex items-center justify-between gap-3 border-b border-border p-4">
        <div className="min-w-0">
          <h1 className="truncate text-sm font-semibold tracking-tight text-slate-50">{t("app.title")}</h1>
          <p className="mt-0.5 text-xs text-slate-500">ERP intelligence workspace</p>
        </div>
        <div className="flex flex-shrink-0 items-center gap-2">
          <button
            type="button"
            onClick={switchLanguage}
            className="rounded-full border border-border bg-surface px-2.5 py-1.5 text-[11px] font-semibold text-zinc-300 hover:border-accent/50 hover:bg-surface-card hover:text-white"
            title={language === "ar" ? "Switch to English" : "التبديل للعربية"}
          >
            {language === "ar" ? "EN" : "AR"}
          </button>
          <ProfileMenu />
        </div>
      </div>
      <div className="space-y-2 p-3">
        <button
          type="button"
          onClick={() => newChat.mutate()}
          className="w-full rounded-xl bg-accent px-3 py-2.5 text-sm font-semibold text-white shadow-lg shadow-black/25 hover:bg-accent-hover"
        >
          + {t("nav.newChat")}
        </button>
        {navBtn("connections", t("nav.connections"))}
        {navBtn("settings", t("nav.settings"))}
      </div>
      <div className="px-3 pb-3">
        <input
          type="search"
          placeholder={t("nav.searchChats")}
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="w-full rounded-xl border border-border bg-surface px-3 py-2 text-sm text-slate-100 placeholder:text-slate-500"
        />
      </div>
      <div className="flex-1 space-y-1 overflow-y-auto px-3 pb-4">
        <p className="px-2 pb-1 text-xs font-semibold uppercase tracking-wide text-slate-500">{t("nav.chats")}</p>
        {chats.map((chat) => (
          <div
            key={chat.id}
            className={`group flex cursor-pointer items-center gap-1 rounded-xl px-2 py-2 text-sm ${
              activeChatId === chat.id
                ? "border border-accent/25 bg-accent/12 text-white"
                : "text-slate-300 hover:bg-surface-card/70 hover:text-white"
            }`}
          >
            <button
              type="button"
              className="flex-1 truncate text-start"
              onClick={() => {
                setActiveChatId(chat.id);
                setView("chat");
              }}
            >
              {chat.title}
            </button>
            <button
              type="button"
              className="hidden rounded-md px-1.5 text-xs text-slate-500 hover:bg-red-500/10 hover:text-red-300 group-hover:block"
              onClick={() => deleteChat.mutate(chat.id)}
            >
              ×
            </button>
          </div>
        ))}
      </div>
    </aside>
  );
}
