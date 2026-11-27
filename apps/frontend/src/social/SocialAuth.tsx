import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";

import { apiGet, apiPost } from "../api/client";
import type { Profile, SocialMe } from "./api";

interface Value {
  me: Profile | null;
  checking: boolean;
  simReady: boolean;
  login: (username: string, password: string) => Promise<void>;
  register: (body: {
    username: string;
    password: string;
    display_name: string;
    lang: "vi" | "en";
  }) => Promise<void>;
  logout: () => Promise<void>;
  refresh: () => void;
}

const Ctx = createContext<Value | null>(null);

/** Phiên thành viên của cổng mạng xã hội (cookie riêng, độc lập với đăng nhập console). */
export function SocialAuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<{ me: Profile | null; simReady: boolean; checking: boolean }>({
    me: null,
    simReady: true,
    checking: true,
  });
  const [nonce, setNonce] = useState(0);

  useEffect(() => {
    apiGet<SocialMe>("/social/me")
      .then((r) => setState({ me: r.profile, simReady: r.sim_ready, checking: false }))
      .catch(() => setState({ me: null, simReady: false, checking: false }));
  }, [nonce]);

  const login = useCallback(async (username: string, password: string) => {
    const r = await apiPost<SocialMe>("/social/login", { username, password });
    setState({ me: r.profile, simReady: true, checking: false });
  }, []);

  const register = useCallback(
    async (body: {
      username: string;
      password: string;
      display_name: string;
      lang: "vi" | "en";
    }) => {
      const r = await apiPost<SocialMe>("/social/register", body);
      setState({ me: r.profile, simReady: true, checking: false });
    },
    [],
  );

  const logout = useCallback(async () => {
    await apiPost<void>("/social/logout").catch(() => undefined);
    setState((s) => ({ ...s, me: null }));
  }, []);

  const refresh = useCallback(() => setNonce((n) => n + 1), []);

  return (
    <Ctx.Provider value={{ ...state, login, register, logout, refresh }}>{children}</Ctx.Provider>
  );
}

export function useSocialAuth(): Value {
  const v = useContext(Ctx);
  if (!v) throw new Error("useSocialAuth phải nằm trong SocialAuthProvider");
  return v;
}
