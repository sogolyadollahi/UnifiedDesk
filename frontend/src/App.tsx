import { useEffect, useState } from "react";

import { getCurrentUser } from "./api/client";
import AutomationsPage from "./pages/AutomationsPage";
import InboxPage from "./pages/InboxPage";
import LoginPage from "./pages/LoginPage";
import { useAuthStore } from "./store/auth";

export default function App() {
  const { token, user, setUser, logout } = useAuthStore();
  const [checkingSession, setCheckingSession] = useState(Boolean(token));
  const [activePage, setActivePage] = useState<"inbox" | "automations">("inbox");

  useEffect(() => {
    if (!token || user) {
      setCheckingSession(false);
      return;
    }
    let active = true;
    getCurrentUser(token)
      .then((currentUser) => {
        if (active) setUser(currentUser);
      })
      .catch(() => {
        if (active) logout();
      })
      .finally(() => {
        if (active) setCheckingSession(false);
      });
    return () => {
      active = false;
    };
  }, [token, user, setUser, logout]);

  if (checkingSession) return <div className="app-loading">Restoring your workspace…</div>;
  if (!token || !user) return <LoginPage />;
  if (activePage === "automations") {
    return <AutomationsPage onNavigate={() => setActivePage("inbox")} />;
  }
  return <InboxPage onNavigate={() => setActivePage("automations")} />;
}
