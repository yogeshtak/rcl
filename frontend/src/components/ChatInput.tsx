import { type KeyboardEvent, useRef, useState } from 'react';
import { ArrowUpIcon } from '@heroicons/react/24/solid';

interface ChatInputProps {
  onSend: (message: string) => void;
  disabled?: boolean;
}

export function ChatInput({ onSend, disabled }: ChatInputProps) {
  const [text, setText] = useState('');
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const handleSend = () => {
    const trimmed = text.trim();
    if (!trimmed || disabled) return;
    onSend(trimmed);
    setText('');
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleInput = () => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = 'auto';
    el.style.height = Math.min(el.scrollHeight, 200) + 'px';
  };

  const canSend = text.trim().length > 0 && !disabled;

  return (
    <div className="px-4 pb-6 pt-2">
      <div
        className="flex items-center gap-2 rounded-2xl border px-4 py-3 shadow-sm"
        style={{ borderColor: '#d1d5db', backgroundColor: '#ffffff' }}
      >
        <textarea
          ref={textareaRef}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onInput={handleInput}
          onKeyDown={handleKeyDown}
          placeholder="Message RCL Assistant…"
          rows={1}
          disabled={disabled}
          className="flex-1 resize-none bg-transparent text-sm outline-none text-gray-900 placeholder-gray-400 disabled:opacity-60"
          style={{ maxHeight: 200, lineHeight: '1.5' }}
        />
        <button
          onClick={handleSend}
          disabled={!canSend}
          className="w-8 h-8 rounded-full flex items-center justify-center transition flex-shrink-0"
          style={{
            backgroundColor: canSend ? '#10a37f' : '#e5e7eb',
            cursor: canSend ? 'pointer' : 'not-allowed',
          }}
        >
          {disabled ? (
            <span
              className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"
            />
          ) : (
            <ArrowUpIcon className="w-4 h-4" style={{ color: canSend ? '#fff' : '#9ca3af' }} />
          )}
        </button>
      </div>
      <p className="text-xs text-center text-gray-400 mt-2">
        RCL Assistant can make mistakes. Verify important information.
      </p>
    </div>
  );
}
