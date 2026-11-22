import type {
  Cotizacion, EntradaResumen, EscaneoReciente, Juego, JuegoNuevo, MetodoPago, Pedido, ResultadoValidacion, Resumen,
  RolInfo, Tarifa, TarifaDatos, TarifaEditada, TokenOut, Usuario, UsuarioEditado, UsuarioNuevo, VentaEmitida,
} from "../types";
import { api } from "./client";

export const login = (email: string, password: string) => api<TokenOut>("/auth/login", { body: { email, password } });
export const me = () => api<Usuario>("/auth/me");

// Consulta (cualquier sesión)
export const getJuegos = () => api<Juego[]>("/juegos");
export const getTarifasJuego = (juegoId: number) => api<Tarifa[]>(`/juegos/${juegoId}/tarifas`);

// Taquillero: el precio NO se envía, lo calcula el servidor
export const cotizar = (items: Pedido[]) => api<Cotizacion>("/ventas/cotizar", { body: { items } });
export const crearVenta = (items: Pedido[], metodo_pago: MetodoPago) => api<VentaEmitida>("/ventas", { body: { items, metodo_pago } });

// Operador
export const validarQr = (payload: string, juego_id: number) => api<ResultadoValidacion>("/validaciones", { body: { payload, juego_id } });
export const getRecientes = (limite = 30) => api<EscaneoReciente[]>(`/validaciones/recientes?limite=${limite}`);

// Supervisor
export const getEntradas = (q: string, limite = 50) => api<EntradaResumen[]>(`/entradas?q=${encodeURIComponent(q)}&limite=${limite}`);
export const anularEntrada = (id: string) => api<{ anulada: boolean }>(`/entradas/${id}/anular`, { method: "POST", body: {} });
export const getResumen = (dias = 7) => api<Resumen>(`/dashboard/resumen?dias=${dias}`);

// Administrador: usuarios
export const getUsuarios = () => api<Usuario[]>("/usuarios");
export const getRoles = () => api<RolInfo[]>("/roles");
export const crearUsuario = (datos: UsuarioNuevo) => api<Usuario>("/usuarios", { body: datos });
export const actualizarUsuario = (id: number, datos: UsuarioEditado) => api<Usuario>(`/usuarios/${id}`, { method: "PUT", body: datos });
export const cambiarPassword = (id: number, password: string) => api<{ ok: boolean }>(`/usuarios/${id}/password`, { body: { password } });

// Administrador: juegos y tarifas por juego
export const getJuegosAdmin = () => api<Juego[]>("/admin/juegos");
export const crearJuego = (datos: JuegoNuevo) => api<Juego>("/admin/juegos", { body: datos });
export const actualizarJuego = (id: number, nombre: string, activo: boolean) => api<Juego>(`/admin/juegos/${id}`, { method: "PUT", body: { nombre, activo } });
export const getTarifasAdmin = (juegoId: number) => api<Tarifa[]>(`/admin/juegos/${juegoId}/tarifas`);
export const crearTarifa = (juegoId: number, datos: TarifaDatos) => api<Tarifa>(`/admin/juegos/${juegoId}/tarifas`, { body: datos });
export const actualizarTarifa = (id: number, datos: TarifaEditada) => api<Tarifa>(`/admin/tarifas/${id}`, { method: "PUT", body: datos });
