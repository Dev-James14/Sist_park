export const soles = (valor: string | number): string => `S/ ${Number(valor).toFixed(2)}`;

export const hora = (iso: string): string =>
  new Date(iso).toLocaleTimeString("es-PE", { hour: "2-digit", minute: "2-digit", timeZone: "America/Lima" });

export const horaConSegundos = (iso: string): string =>
  new Date(iso).toLocaleTimeString("es-PE", { hour: "2-digit", minute: "2-digit", second: "2-digit", timeZone: "America/Lima" });

/** "hasta las 03:30" o, si cruza la medianoche, "hasta las 03:30 (día siguiente)". Las entradas duran 5 horas desde la compra. */
export const vigenciaLegible = (iso: string): string => {
  const dia = (d: Date): string => d.toLocaleDateString("es-PE", { timeZone: "America/Lima" });
  const h = hora(iso);
  return dia(new Date(iso)) === dia(new Date()) ? `hasta las ${h}` : `hasta las ${h} (día siguiente)`;
};

export const fechaHora = (iso: string): string =>
  new Date(iso).toLocaleString("es-PE", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit", timeZone: "America/Lima" });

export const mensajeError = (e: unknown): string => (e instanceof Error ? e.message : "Ocurrió un error");

export const ordenarClaves = <T,>(obj: Record<string, T>): [string, T][] =>
  Object.entries(obj).sort(([a], [b]) => a.localeCompare(b, undefined, { numeric: true }));

/** Texto claro para el operador según el motivo de rechazo que devuelve la API. */
export const motivoLegible = (motivo: string | null, juegoEntrada: string | null = null): string => {
  switch (motivo) {
    case null: return "Acceso permitido";
    case "ya usada": return "Esta entrada ya fue usada";
    case "vencida": return "La entrada está vencida";
    case "anulada": return "La entrada fue anulada";
    case "juego no incluido": return juegoEntrada ? `Esta entrada es solo para ${juegoEntrada}` : "Esta entrada es de otro juego";
    case "firma inválida": return "QR falsificado o alterado";
    case "entrada no existe": return "La entrada no existe en el sistema";
    default: return motivo;
  }
};

export const ETIQUETA_ROL: Record<string, string> = {
  admin: "Administrador", supervisor: "Supervisor", taquillero: "Taquillero", operador: "Operador de juego",
};

export const ETIQUETA_PERMISO: Record<string, string> = {
  vender: "Vender entradas", validar: "Validar entradas (escáner)", anular: "Anular entradas",
  reportes: "Ver el dashboard", usuarios: "Administrar usuarios", tarifas: "Gestionar juegos y tarifas",
};
