import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { api, errorMessage, getToken, setToken, type Role, type User } from "./api/client";

type AuthState = {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<string | null>;
  register: (input: {
    email: string;
    password: string;
    display_name: string;
    role: Role;
  }) => Promise<string | null>;
  logout: () => void;
};

const AuthContext = createContext<AuthState | null>(null);

/** Current user, or an error message (and the stale token is dropped). */
async function fetchMe(): Promise<User | string> {
  const { data, error } = await api.GET("/api/v1/me");
  if (data !== undefined) return data;
  setToken(null);
  return errorMessage(error, "Session expired, please log in again");
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(() => getToken() !== null);

  const loadMe = useCallback(async (): Promise<string | null> => {
    const result = await fetchMe();
    setUser(typeof result === "string" ? null : result);
    return typeof result === "string" ? result : null;
  }, []);

  useEffect(() => {
    if (getToken() === null) return;
    void fetchMe().then((result) => {
      setUser(typeof result === "string" ? null : result);
      setLoading(false);
    });
  }, []);

  const login = useCallback(
    async (email: string, password: string): Promise<string | null> => {
      const { data, error } = await api.POST("/api/v1/auth/login", { body: { email, password } });
      if (data === undefined) return errorMessage(error, "Login failed");
      setToken(data.access_token);
      return loadMe();
    },
    [loadMe],
  );

  const register = useCallback<AuthState["register"]>(
    async (input) => {
      const { error } = await api.POST("/api/v1/auth/register", { body: input });
      if (error !== undefined) return errorMessage(error, "Registration failed");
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
