import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import api, { TokenStore } from '../services/api.js';

const AuthContext = createContext(null);
export const useAuth = () => useContext(AuthContext);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [schema, setSchema] = useState({});
  const [loading, setLoading] = useState(!!TokenStore.access);

  const loadSession = useCallback(async () => {
    const [me, meta] = await Promise.all([api.get('/auth/me/'), api.get('/meta/resources/')]);
    setUser(me.data);
    setSchema(Object.fromEntries(meta.data.map((r) => [r.key, r])));
  }, []);

  useEffect(() => {
    if (!TokenStore.access) return;
    loadSession().catch(() => TokenStore.clear()).finally(() => setLoading(false));
  }, [loadSession]);

  const login = async (username, password) => {
    const { data } = await api.post('/auth/login/', { username, password });
    TokenStore.set(data.access, data.refresh);
    await loadSession();
    return data.user;
  };

  const logout = async () => {
    try { await api.post('/auth/logout/', { refresh: TokenStore.refresh }); } catch { /* ignore */ }
    TokenStore.clear();
    setUser(null); setSchema({});
  };

  const value = useMemo(() => ({
    user, schema, loading, login, logout, refresh: loadSession,
    hasRole: (...roles) => !!user && (user.role === 'super_admin' || roles.includes(user.role)),
    canRead: (key) => !!schema[key],
    canWrite: (key) => !!schema[key]?.can_write,
  }), [user, schema, loading, loadSession]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
