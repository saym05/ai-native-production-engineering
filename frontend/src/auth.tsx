import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { optedOut } from "./funnel";
import { api, getToken, setToken, type Role, type User } from "./api/client";

/** The API error body of a failed attempt, or null on success. */
type Failure = { error: unknown } | null;

type AuthState = {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<Failure>;
  register: (input: {
    email: string;
    password: string;
    display_name: string;
    role: Role;
  }) => Promise<Failure>;
  logout: () => void;
};

const AuthContext = createContext<AuthState | null>(null);

/** Current user, or the failure (and the stale token is dropped). */
async function fetchMe(): Promise<{ user: User } | { error: unknown }> {
  const { data, error } = await api.GET("/api/v1/me");
  if (data !== undefined) return { user: data };
  setToken(null);
  return { error };
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(() => getToken() !== null);

  useEffect(() => {
    if (user && !optedOut()) {
      void api.POST("/api/v1/pilot/return").catch(() => undefined);
    }
  }, [user]);

  const loadMe = useCallback(async (): Promise<Failure> => {
    const result = await fetchMe();
    setUser("user" in result ? result.user : null);
    return "user" in result ? null : result;
  }, []);

  useEffect(() => {
    if (getToken() === null) return;
    void fetchMe()
      .then((result) => {
        setUser("user" in result ? result.user : null);
      })
      .catch(() => {
        setUser(null); // server unreachable: stay logged out, keep the token for next load
      })
      .finally(() => {
        setLoading(false);
      });
  }, []);

  const login = useCallback(
    async (email: string, password: string): Promise<Failure> => {
      const { data, error } = await api.POST("/api/v1/auth/login", { body: { email, password } });
      if (data === undefined) return { error };
      setToken(data.access_token);
      return loadMe();
    },
    [loadMe],
  );

  const register = useCallback<AuthState["register"]>(
    async (input) => {
      const { error } = await api.POST("/api/v1/auth/register", { body: input });
      if (error !== undefined) return { error };
      // Registration returns the user, not a token: log in right away.
      return login(input.email, input.password);
    },
    [login],
  );

  const logout = useCallback(() => {
    setToken(null);
    setUser(null);
  }, []);

  const value = useMemo(
    () => ({ user, loading, login, register, logout }),
    [user, loading, login, register, logout],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (ctx === null) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
