import { QRCodeSVG } from "qrcode.react";
import { useEffect, useState } from "react";
import { cotizar, crearVenta, getJuegos, getTarifasJuego } from "../api/endpoints";
import type { Cotizacion, Juego, MetodoPago, Pedido, Tarifa, VentaEmitida } from "../types";
import { mensajeError, soles, vigenciaLegible } from "../utils/format";

export default function Taquilla() {
  const [juegos, setJuegos] = useState<Juego[]>([]);
  const [juegoId, setJuegoId] = useState<number | null>(null);
  const [tarifas, setTarifas] = useState<Tarifa[]>([]);
  const [edad, setEdad] = useState("");
  const [pedidos, setPedidos] = useState<Pedido[]>([]);
  const [cot, setCot] = useState<Cotizacion | null>(null);
  const [metodo, setMetodo] = useState<MetodoPago>("efectivo");
  const [venta, setVenta] = useState<VentaEmitida | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  const nombreJuego = (id: number): string => juegos.find((j) => j.id === id)?.nombre ?? "—";

  useEffect(() => {
    getJuegos().then((j) => { setJuegos(j); setJuegoId(j[0]?.id ?? null); }).catch((e) => setError(mensajeError(e)));
  }, []);

  // Cada juego tiene sus propias tarifas: al elegir un juego se muestran las de ESE juego
  useEffect(() => {
    if (juegoId === null) return;
    getTarifasJuego(juegoId).then(setTarifas).catch((e) => setError(mensajeError(e)));
  }, [juegoId]);

  /** Pide al servidor el total del pedido (el precio nunca se calcula en el navegador). */
  async function actualizar(nuevos: Pedido[]): Promise<boolean> {
    setError(null);
    if (nuevos.length === 0) { setPedidos([]); setCot(null); return true; }
    try {
      const c = await cotizar(nuevos);
      setPedidos(nuevos); setCot(c);
      return true;
    } catch (e) { setError(mensajeError(e)); return false; }
  }

  async function agregar() {
    const n = Number(edad);
    if (juegoId === null || edad === "" || !Number.isInteger(n) || n < 0 || n > 120) { setError("Escribe una edad entre 0 y 120"); return; }
    if (await actualizar([...pedidos, { juego_id: juegoId, edad: n }])) setEdad("");
  }

  async function cobrar() {
    setEnviando(true); setError(null);
    try { setVenta(await crearVenta(pedidos, metodo)); setPedidos([]); setCot(null); }
    catch (e) { setError(mensajeError(e)); }
    finally { setEnviando(false); }
  }

  // ---------------------------------------------------------------- venta registrada
  if (venta) {
    return (
      <div className="space-y-4">
        <h2 className="text-lg font-bold">Venta #{venta.id} registrada: {soles(venta.total)}</h2>
        <p className="text-sm text-slate-600">Cada entrada vale solo para el juego indicado.</p>
        <div className="grid gap-4 sm:grid-cols-3">
          {venta.entradas.map((e) => (
            <div key={e.id} className="card text-center">
              <p className="mb-1 text-base font-bold text-marca-oscuro">{nombreJuego(e.juego_id)}</p>
              <QRCodeSVG value={e.qr} size={160} className="mx-auto" />
              <p className="mt-2 font-mono text-xl font-bold tracking-widest">{e.codigo}</p>
              <p className="text-sm">{e.categoria} · {e.edad_visitante} años · {soles(e.precio_pagado)}</p>
              <p className="text-xs text-slate-500">Válida {vigenciaLegible(e.valido_hasta)}</p>
            </div>
          ))}
        </div>
        <button className="btn" onClick={() => setVenta(null)}>Nueva venta</button>
      </div>
    );
  }

  // ---------------------------------------------------------------- armar el pedido
  return (
    <div className="grid gap-4 md:grid-cols-5">
      <section className="card space-y-3 md:col-span-3">
        <h2 className="font-bold">1. Elige el juego</h2>
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
          {juegos.map((j) => (
            <button key={j.id} onClick={() => setJuegoId(j.id)}
              className={`rounded border px-2 py-2 text-sm font-semibold ${j.id === juegoId ? "border-marca bg-marca text-white" : "border-slate-300 bg-white hover:bg-slate-100"}`}>
              {j.nombre}
            </button>
          ))}
        </div>

        {juegoId !== null && (
          <>
            <h3 className="pt-2 font-bold">Tarifas de {nombreJuego(juegoId)}</h3>
            <table className="w-full text-sm">
              <thead><tr className="text-left text-xs uppercase text-slate-500"><th>Categoría</th><th>Edades</th><th className="text-right">Precio</th></tr></thead>
              <tbody>{tarifas.map((t) => (
                <tr key={t.id} className="border-t"><td className="py-1">{t.categoria}</td><td>{t.edad_min} a {t.edad_max} años</td><td className="text-right">{soles(t.precio)}</td></tr>
              ))}</tbody>
            </table>
            {tarifas.length === 0 && <p className="text-sm text-red-600">Este juego no tiene tarifas activas: no se puede vender.</p>}

            <h3 className="pt-2 font-bold">2. Edad del visitante</h3>
            <div className="flex gap-2">
              <input className="input" type="number" min={0} max={120} placeholder="Edad" value={edad}
                     onChange={(e) => setEdad(e.target.value)} onKeyDown={(e) => e.key === "Enter" && void agregar()} />
              <button className="btn whitespace-nowrap" disabled={tarifas.length === 0} onClick={() => void agregar()}>+ Agregar a {nombreJuego(juegoId)}</button>
            </div>
          </>
        )}
      </section>

      <aside className="card space-y-3 md:col-span-2">
        <h2 className="font-bold">Pedido</h2>
        {!cot || cot.lineas.length === 0 ? (
          <p className="text-sm text-slate-500">Todavía no hay entradas. Elige un juego y agrega la edad de cada visitante.</p>
        ) : (
          <ul className="divide-y text-sm">
            {cot.lineas.map((l, i) => (
              <li key={i} className="flex items-center justify-between gap-2 py-1">
                <span><b>{nombreJuego(l.juego_id)}</b><br /><span className="text-xs text-slate-500">{l.categoria} · {l.edad} años</span></span>
                <span className="flex items-center gap-3">
                  {soles(l.precio)}
                  <button className="text-red-600" onClick={() => void actualizar(pedidos.filter((_, j) => j !== i))}>Quitar</button>
                </span>
              </li>
            ))}
          </ul>
        )}
        <p className="text-2xl font-bold text-marca-oscuro">{soles(cot?.total ?? 0)}</p>
        <div className="flex gap-4 text-sm">
          {(["efectivo", "tarjeta"] as const).map((m) => (
            <label key={m}><input type="radio" checked={metodo === m} onChange={() => setMetodo(m)} /> {m}</label>
          ))}
        </div>
        {error && <p className="rounded bg-red-50 p-2 text-sm text-red-700">{error}</p>}
        <button className="btn w-full" disabled={pedidos.length === 0 || enviando} onClick={() => void cobrar()}>
          {enviando ? "Registrando..." : "Cobrar y emitir entradas"}
        </button>
        <p className="text-xs text-slate-500">El precio lo calcula el servidor con las tarifas de cada juego.</p>
      </aside>
    </div>
  );
}
