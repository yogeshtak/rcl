import ReactMarkdown from 'react-markdown';
import botImage from '../assets/bot_image.png';
import type { Message } from '../types';

interface MessageBubbleProps {
  message: Message;
  onClarificationSelect?: (option: string) => void;
}

export function MessageBubble({ message, onClarificationSelect }: MessageBubbleProps) {
  const isUser = message.role === 'user';

  if (isUser) {
    return (
      <div className="flex justify-end mb-4">
        <div
          className="max-w-[70%] rounded-2xl px-4 py-3 text-sm leading-relaxed text-gray-900 whitespace-pre-wrap"
          style={{ backgroundColor: '#f4f4f4' }}
        >
          {message.content}
        </div>
      </div>
    );
  }

  return (
    <div className="flex gap-3 mb-4">
      <div className="w-7 h-7 rounded-full flex-shrink-0 mt-0.5 overflow-hidden bg-gray-100 flex items-center justify-center">
        <img src={botImage} alt="Assistant" className="w-full h-full object-contain" />
      </div>
      <div className="max-w-[70%] text-sm leading-relaxed text-gray-900 py-1">
        <div className="prose prose-sm max-w-none">
          <ReactMarkdown>{message.content}</ReactMarkdown>
        </div>
        {message.is_clarification && message.clarification_options && message.clarification_options.length > 0 && (
          <div className="flex flex-wrap gap-2 mt-3">
            {message.clarification_options.map((opt) => (
              <button
                key={opt}
                onClick={() => onClarificationSelect?.(opt)}
                className="text-xs px-3 py-1.5 rounded-full border border-gray-300 hover:border-gray-500 hover:bg-gray-50 transition text-gray-700"
              >
                {opt}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
