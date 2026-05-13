import { useState } from 'react';
import {
  PencilSquareIcon,
  TrashIcon,
  ArrowRightStartOnRectangleIcon,
  Bars3Icon,
} from '@heroicons/react/24/outline';
import logo from '../assets/logo.png';
import { deleteChat } from '../api';
import type { ChatSession } from '../types';

interface SidebarProps {
  chats: ChatSession[];
  activeChatId: string | null;
  username: string;
  isOpen: boolean;
  onToggle: () => void;
  onSelectChat: (id: string) => void;
  onNewChat: () => void;
  onDeleteChat: (id: string) => void;
  onLogout: () => void;
}

function groupByDate(chats: ChatSession[]) {
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const yesterday = new Date(today);
  yesterday.setDate(today.getDate() - 1);
  const sevenDaysAgo = new Date(today);
  sevenDaysAgo.setDate(today.getDate() - 7);

  const groups: Record<string, ChatSession[]> = {
    Today: [],
    Yesterday: [],
    'Previous 7 Days': [],
    Older: [],
  };

  for (const chat of chats) {
    const d = new Date(chat.updated_at);
    d.setHours(0, 0, 0, 0);
    if (d >= today) groups['Today'].push(chat);
    else if (d >= yesterday) groups['Yesterday'].push(chat);
    else if (d >= sevenDaysAgo) groups['Previous 7 Days'].push(chat);
    else groups['Older'].push(chat);
  }
  return groups;
}

export function Sidebar({
  chats,
  activeChatId,
  username,
  isOpen,
  onToggle,
  onSelectChat,
  onNewChat,
  onDeleteChat,
  onLogout,
}: SidebarProps) {
  const [hoveredId, setHoveredId] = useState<string | null>(null);
  const groups = groupByDate(chats);
  const initial = username.charAt(0).toUpperCase();

  const handleDelete = async (e: React.MouseEvent, chatId: string) => {
    e.stopPropagation();
    try {
      await deleteChat(chatId);
      onDeleteChat(chatId);
    } catch {
      // silently ignore
    }
  };

  return (
    <aside
      style={{
        width: isOpen ? 260 : 0,
        minWidth: 0,
        backgroundColor: '#f7f7f8',
        borderRight: isOpen ? '1px solid #e5e5e5' : 'none',
        transition: 'width 0.25s ease, border 0.25s ease',
      }}
      className="flex flex-col h-screen overflow-hidden flex-shrink-0"
    >
      {/* Top */}
      <div className="flex items-center justify-between px-3 pt-4 pb-2 min-w-[260px]">
        <div className="flex items-center gap-2">
          <button
            onClick={onToggle}
            title="Close sidebar"
            className="p-1.5 rounded-lg hover:bg-gray-200 transition text-gray-600"
          >
            <Bars3Icon className="w-5 h-5" />
          </button>
          <img src={logo} alt="RCL" className="h-7 object-contain" />
        </div>
        <button
          onClick={onNewChat}
          title="New chat"
          className="p-1.5 rounded-lg hover:bg-gray-200 transition text-gray-600"
        >
          <PencilSquareIcon className="w-5 h-5" />
        </button>
      </div>

      {/* Chat list */}
      <nav className="flex-1 overflow-y-auto px-2 py-1 min-w-[260px]">
        {Object.entries(groups).map(([label, items]) =>
          items.length === 0 ? null : (
            <div key={label} className="mb-3">
              <p className="text-xs text-gray-400 font-medium px-2 py-1">{label}</p>
              {items.map((chat) => (
                <div
                  key={chat.id}
                  onClick={() => onSelectChat(chat.id)}
                  onMouseEnter={() => setHoveredId(chat.id)}
                  onMouseLeave={() => setHoveredId(null)}
                  className={`flex items-center justify-between rounded-lg px-2 py-2 cursor-pointer text-sm transition group ${
                    activeChatId === chat.id
                      ? 'bg-gray-200 text-gray-900'
                      : 'hover:bg-gray-200 text-gray-700'
                  }`}
                >
                  <span className="truncate flex-1">{chat.title}</span>
                  {hoveredId === chat.id && (
                    <button
                      onClick={(e) => handleDelete(e, chat.id)}
                      className="ml-1 p-0.5 text-gray-400 hover:text-red-500 transition flex-shrink-0"
                    >
                      <TrashIcon className="w-4 h-4" />
                    </button>
                  )}
                </div>
              ))}
            </div>
          )
        )}
        {chats.length === 0 && (
          <p className="text-xs text-gray-400 text-center mt-8 px-4">
            No chats yet. Start a new conversation.
          </p>
        )}
      </nav>

      {/* Bottom user profile */}
      <div className="px-3 py-3 border-t border-gray-200 flex items-center gap-2 min-w-[260px]">
        <div
          className="w-8 h-8 rounded-full flex items-center justify-center text-white text-sm font-semibold flex-shrink-0"
          style={{ backgroundColor: '#10a37f' }}
        >
          {initial}
        </div>
        <span className="flex-1 text-sm text-gray-700 truncate font-medium">{username}</span>
        <button
          onClick={onLogout}
          title="Sign out"
          className="p-1.5 rounded-lg hover:bg-gray-200 transition text-gray-500"
        >
          <ArrowRightStartOnRectangleIcon className="w-5 h-5" />
        </button>
      </div>
    </aside>
  );
}
