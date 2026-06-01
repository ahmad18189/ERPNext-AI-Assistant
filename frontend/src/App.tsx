import { useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { api, SessionInfo } from "@/api/client";
import { useAppStore } from "@/store/appStore";
import { Sidebar } from "@/components/Sidebar";
import { ChatWindow } from "@/components/ChatWindow";
import { ContextPanel } from "@/components/ContextPanel";
import { ConnectionWizard } from "@/components/ConnectionWizard";
import { ConnectionsPage } from "@/components/ConnectionsPage";
import { SettingsPage } from "@/components/SettingsPage";

export default function App() {
  const { i18n } = useTranslation();
  const { view, setView, language, setLanguage } = useAppStore();

  const { data: session, isLoading } = useQuery({
    queryKey: ["session"],
    queryFn: async () => (await api.get<SessionInfo>("/api/session")).data,
    retry: 2,
  });

  useEffect(() => {
    document.documentElement.lang = language;
    document.documentElement.dir = language === "ar" ? "rtl" : "ltr";
    i18n.changeLanguage(language);
  }, [language, i18n]);

  useEffect(() => {
    if (!isLoading && !session?.active_connection_id && view === "chat") {
      const hasConnections = session !== undefined;
      if (!hasConnections || !session?.active_connection_id) {
        setView("wizard");
      }
    }
  }, [isLoading, session, view, setView]);

  useEffect(() => {
    if (session?.language && session.language !== language) {
      setLanguage(session.language);
    }
  }, [session, language, setLanguage]);

  const mainContent = () => {
    if (view === "wizard") return <ConnectionWizard />;
    if (view === "connections") return <ConnectionsPage />;
    if (view === "settings") return <SettingsPage />;
    return <ChatWindow />;
  };
  const showSidebar = Boolean(session?.active_connection_id);

  return (
    <div className="flex h-screen overflow-hidden bg-surface text-slate-100">
      {showSidebar && <Sidebar />}
      <div className="flex flex-1 flex-col min-w-0">
        <div className="relative flex flex-1 min-h-0 bg-surface">
          {mainContent()}
          {view === "chat" && <ContextPanel />}
        </div>
      </div>
    </div>
  );
}
