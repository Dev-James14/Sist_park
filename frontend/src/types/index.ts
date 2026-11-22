export type Rol = "admin" | "supervisor" | "taquillero" | "operador";

export interface Usuario {
  id: number; nombre: string; email: string; rol: Rol; activo: boolean;
  puesto?: string | null; juego_asignado_id?: number | null;
}
export interface TokenOut { access_token: string; token_type: string; usuario: Usuario }
export interface Juego { id: number; nombre: string; activo?: boolean }
/** Tarifa de UN juego: cada juego tiene sus propios rangos de edad y precios */
export interface Tarifa { id: number; juego_id: number; categoria: string; edad_min: number; edad_max: number; precio: string; activa: boolean }
export interface TarifaDatos { categoria: string; edad_min: number; edad_max: number; precio: number }
export interface TarifaEditada extends TarifaDatos { activa: boolean }
export interface JuegoNuevo { nombre: string; precio_adulto: number }
export interface RolInfo { nombre: Rol; permisos: string[] }

export interface UsuarioNuevo {
  nombre: string; email: string; password: string; rol: Rol; puesto: string | null; juego_asignado_id: number | null;
}
export interface UsuarioEditado {
  nombre: string; email: string; rol: Rol; activo: boolean; puesto: string | null; juego_asignado_id: number | null;
}

export type MetodoPago = "efectivo" | "tarjeta";
/** Una entrada pedida: para qué juego y qué edad (el precio lo calcula el servidor) */
export interface Pedido { juego_id: number; edad: number }
export interface LineaCotizada { juego_id: number; edad: number; categoria: string; precio: string }
export interface Cotizacion { lineas: LineaCotizada[]; total: string }
export interface EntradaEmitida {
  id: string; codigo: string; juego_id: number; categoria: string; edad_visitante: number;
  precio_pagado: string; valido_hasta: string; qr: string;
}
export interface VentaEmitida { id: number; total: string; metodo_pago: MetodoPago; entradas: EntradaEmitida[] }

/** Respuesta de POST /validaciones */
export interface ResultadoValidacion {
  aceptada: boolean; motivo: string | null; codigo: string | null;
  categoria: string | null; edad_visitante: number | null; valido_hasta: string | null;
  juego_entrada: string | null;     // el juego para el que SÍ vale la entrada
}
/** Respuesta de GET /validaciones/recientes */
export interface EscaneoReciente {
  codigo: string | null; aceptada: boolean; motivo: string | null;
  categoria: string | null; edad_visitante: number | null; juego: string; hora: string;
}
/** Una fila del historial del escáner (tanto los recién leídos como los traídos del servidor) */
export interface Escaneo {
  clave: string; codigo: string; aceptada: boolean; motivo: string | null;
  categoria: string | null; edad: number | null; juego: string; hora: string; valido_hasta: string | null;
  juegoEntrada: string | null;
}
/** Fila de la pantalla de anulación del supervisor */
export interface EntradaResumen {
  id: string; codigo: string; juego: string; categoria: string; edad_visitante: number; precio_pagado: string;
  estado: "activa" | "usada" | "anulada"; creada_en: string; usada_en: string | null; taquillero: string;
}

export interface Resumen {
  total_ingresos: string;
  entradas_vendidas: number;
  ingresos_por_dia: Record<string, string>;
  ventas_por_categoria: Record<string, number>;
  ingresos_por_taquillero: Record<string, string>;
  ingresos_por_juego: Record<string, string>;
  afluencia_por_hora: Record<string, number>;
}
