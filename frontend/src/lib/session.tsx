"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, ApiError } from "./api";

export type User = {
  id: number;
  email: string;
  full_name: string;
  mobile_no: string;
  roles: string[];
  is_superuser: boolean;
};

type Session = {
  user: User | null;
  loading: boolean;
  refresh: () => Promise<void>;
  signOut: () => Promise<void>;
  can: (...roles: string[]) => boolean;
};

const SessionContext = createContext<Session | null>(null);

export function SessionProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    try {
      setUser(await api<User>("auth/me"));
    } catch (error) {
      if (!(error instanceof ApiError)) throw error;
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    // Loading the signed-in person once is the point of this effect.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    refresh();
  }, [refresh]);

  const signOut = useCallback(async () => {
    await api("auth/logout", { method: "POST" });
    setUser(null);
  }, []);

  const can = useCallback(
    (...roles: string[]) => !!user && (user.is_superuser || roles.some((role) => user.roles.includes(role))),
    [user],
  );

  return <SessionContext value={{ user, loading, refresh, signOut, can }}>{children}</SessionContext>;
}

export function useSession() {
  const session = useContext(SessionContext);
  if (!session) throw new Error("useSession must be used inside SessionProvider");
  return session;
}
