import { useCallback, useEffect, useState } from 'react';
import type { AuthUser } from '../types';

function parseJwtExpiry(token: string): number | null {
  try {
    const payload = JSON.parse(atob(token.split('.')[1]));
    return payload.exp ?? null;
  } catch {
    return null;
  }
}

export function useAuth() {
  const [user, setUser] = useState<AuthUser | null>(() => {
    const token = localStorage.getItem('token');
    const username = localStorage.getItem('username');
    if (!token || !username) return null;
    const exp = parseJwtExpiry(token);
    if (exp && Date.now() / 1000 > exp) {
      localStorage.removeItem('token');
      localStorage.removeItem('username');
      return null;
    }
    return { token, username };
  });

  useEffect(() => {
    if (!user) return;
    const exp = parseJwtExpiry(user.token);
    if (!exp) return;
    const ms = exp * 1000 - Date.now();
    if (ms <= 0) {
      logout();
      return;
    }
    const t = setTimeout(logout, ms);
    return () => clearTimeout(t);
  }, [user]);

  const login = useCallback((token: string, username: string) => {
    localStorage.setItem('token', token);
    localStorage.setItem('username', username);
    setUser({ token, username });
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem('token');
    localStorage.removeItem('username');
    setUser(null);
  }, []);

  return { user, login, logout };
}
