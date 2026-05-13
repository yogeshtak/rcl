import { useCallback, useEffect, useState } from 'react';
import { BrowserRouter, Navigate, Route, Routes, useNavigate } from 'react-router-dom';
import { Bars3Icon } from '@heroicons/react/24/outline';
import { Login } from './components/Login';
import { Sidebar } from './components/Sidebar';
import { ChatWindow } from './components/ChatWindow';
import { useAuth } from './hooks/useAuth';
import { createChat, fetchChats } from './api';
import type { ChatSession } from './types';

function MainLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [chats, setChats] = useState<ChatSession[]>([]);
  const [activeChatId, setActiveChatId] = useState<string | null>(null);

  useEffect(() => {
    fetchChats()
      .then((r) => {
        setChats(r.data);
        if (r.data.length > 0) setActiveChatId(r.data[0].id);
      })
      .catch(() => {});
  }, []);

  const handleNewChat = async () => {
    try {
      const { data } = await createChat();
      setChats((prev) => [data, ...prev]);
      setActiveChatId(data.id);
    } catch {}
  };

  const handleDeleteChat = (id: string) => {
    setChats((prev) => prev.filter((c) => c.id !== id));
    if (activeChatId === id) {
      const remaining = chats.filter((c) => c.id !== id);
      setActiveChatId(remaining.length > 0 ? remaining[0].id : null);
    }
  };

  const handleFirstMessage = useCallback((chatId: string, title: string) => {
    setChats((prev) =>
      prev.map((c) =>
        c.id === chatId ? { ...c, title, updated_at: new Date().toISOString() } : c
      )
    );
  }, []);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  if (!user) return <Navigate to="/login" replace />;

  return (
    <div className="flex h-screen w-full overflow-hidden">
      <Sidebar
        chats={chats}
        activeChatId={activeChatId}
        username={user.username}
        isOpen={sidebarOpen}
        onToggle={() => setSidebarOpen((o) => !o)}
        onSelectChat={setActiveChatId}
        onNewChat={handleNewChat}
        onDeleteChat={handleDeleteChat}
        onLogout={handleLogout}
      />
      <div className="relative flex-1 overflow-hidden">
        {!sidebarOpen && (
          <button
            onClick={() => setSidebarOpen(true)}
            title="Open sidebar"
            className="absolute top-3 left-3 z-10 p-1.5 rounded-lg hover:bg-gray-100 transition text-gray-600"
          >
            <Bars3Icon className="w-5 h-5" />
          </button>
        )}
        <ChatWindow
          chatId={activeChatId}
          onFirstMessage={handleFirstMessage}
        />
      </div>
    </div>
  );
}

function RequireAuth({ children }: { children: React.ReactNode }) {
  const { user } = useAuth();
  return user ? <>{children}</> : <Navigate to="/login" replace />;
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route
          path="/"
          element={
            <RequireAuth>
              <MainLayout />
            </RequireAuth>
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
