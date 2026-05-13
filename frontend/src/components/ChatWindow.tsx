import { useEffect, useRef, useState } from 'react';
import logo from '../assets/logo.png';
import { fetchMessages, sendMessage } from '../api';
import { MessageBubble } from './MessageBubble';
import { ChatInput } from './ChatInput';
import type { Message } from '../types';

interface ChatWindowProps {
  chatId: string | null;
  onFirstMessage: (chatId: string, title: string) => void;
}

const SUGGESTIONS = [
  'Summarise today\'s blocked orders',
  'Which SKUs have low ATP inventory?',
  'Show orders with future PO flags',
  'What is the UFR% for Neutrogena Sun Care?',
];

export function ChatWindow({ chatId, onFirstMessage }: ChatWindowProps) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [sending, setSending] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);
  const isFirstMessage = useRef(true);

  useEffect(() => {
    setMessages([]);
    isFirstMessage.current = true;
    if (!chatId) return;
    fetchMessages(chatId)
      .then((r) => {
        setMessages(r.data);
        isFirstMessage.current = r.data.length === 0;
      })
      .catch(() => {});
  }, [chatId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSend = async (content: string) => {
    if (!chatId || sending) return;
    setSending(true);

    const optimisticUser: Message = {
      id: `opt-${Date.now()}`,
      chat_id: chatId,
      role: 'user',
      content,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimisticUser]);

    try {
      const { data } = await sendMessage(chatId, content);
      setMessages((prev) =>
        prev
          .filter((m) => m.id !== optimisticUser.id)
          .concat([data.user_message, data.assistant_message])
      );
      if (isFirstMessage.current) {
        onFirstMessage(chatId, content.slice(0, 60));
        isFirstMessage.current = false;
      }
    } catch {
      setMessages((prev) => prev.filter((m) => m.id !== optimisticUser.id));
    } finally {
      setSending(false);
    }
  };

  const isEmpty = messages.length === 0;

  return (
    <main className="flex flex-col flex-1 h-screen overflow-hidden bg-white">
      {isEmpty ? (
        <div className="flex-1 flex flex-col items-center justify-center gap-6 px-4">
          <img src={logo} alt="RCL" className="h-16 object-contain" />
          <h2 className="text-2xl font-semibold text-gray-900">
            How can I help you today?
          </h2>
          {chatId && (
            <div className="grid grid-cols-2 gap-3 max-w-xl w-full">
              {SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  onClick={() => handleSend(s)}
                  disabled={sending}
                  className="text-left text-sm text-gray-700 border border-gray-200 rounded-xl px-4 py-3 hover:bg-gray-50 hover:border-gray-300 transition disabled:opacity-50"
                >
                  {s}
                </button>
              ))}
            </div>
          )}
          {!chatId && (
            <p className="text-sm text-gray-400">
              Start a new chat from the sidebar.
            </p>
          )}
        </div>
      ) : (
        <div className="flex-1 overflow-y-auto px-4 py-6 max-w-3xl w-full mx-auto">
          {messages.map((m) => (
            <MessageBubble
              key={m.id}
              message={m}
              onClarificationSelect={(option) => handleSend(option)}
            />
          ))}
          <div ref={bottomRef} />
        </div>
      )}

      {chatId && (
        <div className="max-w-3xl w-full mx-auto">
          <ChatInput onSend={handleSend} disabled={sending} />
        </div>
      )}
    </main>
  );
}
