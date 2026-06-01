import { create } from "zustand";

export type View = "chat" | "connections" | "settings" | "wizard";

interface AppState {
  view: View;
  activeChatId: number | null;
  language: string;
  searchQuery: string;
  contextDoctype: string | null;
  contextReport: string | null;
  setView: (v: View) => void;
  setActiveChatId: (id: number | null) => void;
  setLanguage: (lang: string) => void;
  setSearchQuery: (q: string) => void;
  setContext: (doctype: string | null, report: string | null) => void;
  resetForLogout: () => void;
}

export const useAppStore = create<AppState>((set) => ({
  view: "chat",
  activeChatId: null,
  language: localStorage.getItem("language") || "en",
  searchQuery: "",
  contextDoctype: null,
  contextReport: null,
  setView: (view) => set({ view }),
  setActiveChatId: (activeChatId) => set({ activeChatId }),
  setLanguage: (language) => {
    localStorage.setItem("language", language);
    document.documentElement.lang = language;
    document.documentElement.dir = language === "ar" ? "rtl" : "ltr";
    set({ language });
  },
  setSearchQuery: (searchQuery) => set({ searchQuery }),
  setContext: (contextDoctype, contextReport) => set({ contextDoctype, contextReport }),
  resetForLogout: () =>
    set((state) => ({
      view: "wizard",
      activeChatId: null,
      searchQuery: "",
      contextDoctype: null,
      contextReport: null,
      language: state.language,
    })),
}));
