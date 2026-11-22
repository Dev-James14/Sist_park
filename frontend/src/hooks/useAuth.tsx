import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { guardarToken, leerToken } from "../api/client";
import * as endpoints from "../api/endpoints";
import type { Usuario } from "../types";

interface AuthCtx {
  usuario: Usuario | null;
  cargando: boolean;
  entrar: (email: string, password: string) => Promise<Usuario>;
  salir: () => void;
}

const Ctx = createContext<AuthCtx | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<Usuario | null>(null);
  const [cargando, setCargando] = useState<boolean>(!!leerToken());

  useEffect(() => {
    if (!leerToken()) return;
    endpoints.me().then(setUsuario).catch(() => guardarToken(null)).finally(() => setCargando(false));
  }, []);

  const entrar = useCallback(async (email: string, password: string) => {
    const r = await endpoints.login(email, password);
    guardarToken(r.access_token);
    setUsuario(r.usuario);
    return r.usuario;
  }, []);

  const salir = useCallback(() => { guardarToken(null); setUsuario(null); }, []);
  const valor = useMemo(() => ({ usuario, cargando, entrar, salir }), [usuario, cargando, entrar, salir]);
  return <Ctx.Provider value={valor}>{children}</Ctx.Provider>;
}

export function useAuth(): AuthCtx {
  const c = useContext(Ctx);
  if (!c) throw new Error("useAuth debe usarse dentro de <AuthProvider>");
  return c;
}
