// Cliente HTTP mínimo. FUNCIONAL: funciones que reciben datos y devuelven promesas tipadas.
const BASE = import.meta.env.VITE_API_URL ?? "http://localhost:8000";
const CLAVE = "token";

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

export const leerToken = (): string | null => localStorage.getItem(CLAVE);
export const guardarToken = (t: string | null): void =>
  t ? localStorage.setItem(CLAVE, t) : localStorage.removeItem(CLAVE);

export async function api<T>(ruta: string, opciones: { method?: string; body?: unknown } = {}): Promise<T> {
  const token = leerToken();
  const resp = await fetch(`${BASE}${ruta}`, {
    method: opciones.method ?? (opciones.body ? "POST" : "GET"),
    headers: { "Content-Type": "application/json", ...(token ? { Authorization: `Bearer ${token}` } : {}) },
    body: opciones.body ? JSON.stringify(opciones.body) : undefined,
  });
  if (!resp.ok) {
    const detalle = await resp.json().catch(() => ({}));
    throw new ApiError(resp.status, typeof detalle.detail === "string" ? detalle.detail : "Error en la solicitud");
  }
  return resp.json() as Promise<T>;
}
