import axios from 'axios';
import type { ChatSession, Message } from './types';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? 'http://localhost:8000',
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (r) => r,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem('token');
      localStorage.removeItem('username');
      window.location.href = '/login';
    }
    return Promise.reject(err);
  }
);

export const login = (username: string, password: string) =>
  api.post<{ access_token: string }>('/api/auth/login', { username, password });

export const fetchChats = () =>
  api.get<ChatSession[]>('/api/chats');

export const createChat = () =>
  api.post<ChatSession>('/api/chats');

export const deleteChat = (chatId: string) =>
  api.delete(`/api/chats/${chatId}`);

export const fetchMessages = (chatId: string) =>
  api.get<Message[]>(`/api/chats/${chatId}/messages`);

export const sendMessage = (chatId: string, content: string) =>
  api.post<{ user_message: Message; assistant_message: Message }>(
    `/api/chats/${chatId}/messages`,
    { content }
  );
