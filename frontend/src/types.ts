export interface ChatSession {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface Message {
  id: string;
  chat_id: string;
  role: 'user' | 'assistant';
  content: string;
  created_at: string;
  // Set when the assistant is asking the user to clarify
  is_clarification?: boolean;
  clarification_options?: string[] | null;
}

export interface AuthUser {
  username: string;
  token: string;
}
