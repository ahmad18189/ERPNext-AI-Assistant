import { useTranslation } from "react-i18next";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, Chat } from "@/api/client";
import { useAppStore } from "@/store/appStore";
import { ProfileMenu } from "./ProfileMenu";

export function Sidebar() {
  const { t } = useTranslation();
  const { view, setView, activeChatId, setActiveChatId, searchQuery, setSearchQuery } =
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

  const navBtn = (id: typeof view, label: string) => (
    <button
      type="button"
      onClick={() => setView(id)}
      className={`w-full rounded px-3 py-2 text-start text-sm ${
        view === id ? "bg-accent/30 text-white" : "text-gray-300 hover:bg-surface-card"
      }`}
    >
      {label}
    </button>
  );

  return (
    <aside className="flex w-64 flex-col border-e border-gray-800 bg-surface-light">
      <div className="flex items-center justify-between border-b border-gray-800 p-3">
        <h1 className="text-sm font-bold truncate">{t("app.title")}</h1>
        <ProfileMenu />
      </div>
      <div className="p-2 space-y-1">
        <button
          type="button"
          onClick={() => newChat.mutate()}
          className="w-full rounded bg-accent px-3 py-2 text-sm font-medium hover:bg-accent/90"
        >
          + {t("nav.newChat")}
        </button>
        {navBtn("connections", t("nav.connections"))}
        {navBtn("settings", t("nav.settings"))}
      </div>
      <div className="px-2 pb-2">
        <input
          type="search"
          placeholder={t("nav.searchChats")}
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="w-full rounded border border-gray-700 bg-surface px-2 py-1.5 text-sm"
        />
      </div>
      <div className="flex-1 overflow-y-auto px-2 space-y-1">
        <p className="px-2 text-xs text-gray-500 uppercase">{t("nav.chats")}</p>
        {chats.map((chat) => (
          <div
            key={chat.id}
            className={`group flex items-center gap-1 rounded px-2 py-1.5 text-sm cursor-pointer ${
              activeChatId === chat.id ? "bg-surface-card" : "hover:bg-surface-card/50"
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
              className="hidden group-hover:block text-gray-500 hover:text-red-400 text-xs"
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
