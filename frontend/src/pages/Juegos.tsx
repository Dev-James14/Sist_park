import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  actualizarJuego, actualizarTarifa, crearJuego, crearTarifa, getJuegosAdmin, getTarifasAdmin,
} from "../api/endpoints";
import type { Juego, Tarifa, TarifaDatos } from "../types";
import { mensajeError } from "../utils/format";

// ------------------------------------------------------------------ fila editable de una tarifa
function FilaTarifa({ tarifa, onGuardar }: { tarifa: Tarifa; onGuardar: (d: TarifaDatos & { activa: boolean }) => Promise<void> }) {
  const [categoria, setCategoria] = useState(tarifa.categoria);
  const [min, setMin] = useState(String(tarifa.edad_min));
  const [max, setMax] = useState(String(tarifa.edad_max));
  const [precio, setPrecio] = useState(Number(tarifa.precio).toFixed(2));
  const [activa, setActiva] = useState(tarifa.activa);
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  const cambio = categoria !== tarifa.categoria || Number(min) !== tarifa.edad_min || Number(max) !== tarifa.edad_max
    || Number(precio) !== Number(tarifa.precio) || activa !== tarifa.activa;

  async function guardar() {
    setError(null); setEnviando(true);
    try { await onGuardar({ categoria, edad_min: Number(min), edad_max: Number(max), precio: Number(precio), activa }); }
    catch (e) { setError(mensajeError(e)); }
    finally { setEnviando(false); }
  }

  return (
    <>
      <tr className={`border-t ${activa ? "" : "bg-slate-50 text-slate-400"}`}>
        <td className="py-1 pr-2"><input className="input" value={categoria} onChange={(e) => setCategoria(e.target.value)} maxLength={30} /></td>
        <td className="pr-2"><input className="input w-20" type="number" min={0} max={120} value={min} onChange={(e) => setMin(e.target.value)} /></td>
        <td className="pr-2"><input className="input w-20" type="number" min={0} max={120} value={max} onChange={(e) => setMax(e.target.value)} /></td>
        <td className="pr-2"><input className="input w-24" type="number" min={0} step="0.01" value={precio} onChange={(e) => setPrecio(e.target.value)} /></td>
        <td className="pr-2 text-center"><input type="checkbox" checked={activa} onChange={(e) => setActiva(e.target.checked)} title="Una tarifa desactivada no se vende" /></td>
        <td><button className="btn" disabled={!cambio || enviando} onClick={() => void guardar()}>{enviando ? "..." : "Guardar"}</button></td>
      </tr>
      {error && <tr><td colSpan={6} className="pb-1 text-sm text-red-700">{error}</td></tr>}
    </>
  );
}

// ------------------------------------------------------------------ fila para agregar una tarifa
function NuevaTarifa({ onCrear }: { onCrear: (d: TarifaDatos) => Promise<void> }) {
  const [categoria, setCategoria] = useState("");
  const [min, setMin] = useState("");
  const [max, setMax] = useState("");
  const [precio, setPrecio] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function crear(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await onCrear({ categoria, edad_min: Number(min), edad_max: Number(max), precio: Number(precio) });
      setCategoria(""); setMin(""); setMax(""); setPrecio("");
    } catch (err) { setError(mensajeError(err)); }
  }

  return (
    <form onSubmit={crear} className="mt-3 space-y-2 rounded bg-slate-50 p-3">
      <p className="text-sm font-semibold">Agregar una categoría a este juego</p>
      <div className="flex flex-wrap gap-2">
        <input className="input w-40" placeholder="Categoría" value={categoria} onChange={(e) => setCategoria(e.target.value)} required maxLength={30} />
        <input className="input w-24" type="number" min={0} max={120} placeholder="Edad mín." value={min} onChange={(e) => setMin(e.target.value)} required />
        <input className="input w-24" type="number" min={0} max={120} placeholder="Edad máx." value={max} onChange={(e) => setMax(e.target.value)} required />
        <input className="input w-28" type="number" min={0} step="0.01" placeholder="Precio S/" value={precio} onChange={(e) => setPrecio(e.target.value)} required />
        <button className="btn">Agregar</button>
      </div>
      {error && <p className="text-sm text-red-700">{error}</p>}
    </form>
  );
}

// ------------------------------------------------------------------ pantalla
export default function Juegos() {
  const [juegos, setJuegos] = useState<Juego[]>([]);
  const [selId, setSelId] = useState<number | null>(null);
  const [tarifas, setTarifas] = useState<Tarifa[]>([]);
  const [nombre, setNombre] = useState("");
  const [nuevo, setNuevo] = useState(false);
  const [nuevoNombre, setNuevoNombre] = useState("");
  const [nuevoPrecio, setNuevoPrecio] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);

  const sel = juegos.find((j) => j.id === selId) ?? null;

  const cargarJuegos = useCallback(async (seleccionar?: number) => {
    try {
      const lista = await getJuegosAdmin();
      setJuegos(lista);
      setSelId((actual) => seleccionar ?? actual ?? lista[0]?.id ?? null);
    } catch (e) { setError(mensajeError(e)); }
  }, []);
  const cargarTarifas = useCallback(async (id: number) => {
    try { setTarifas(await getTarifasAdmin(id)); } catch (e) { setError(mensajeError(e)); }
  }, []);

  useEffect(() => { void cargarJuegos(); }, [cargarJuegos]);
  useEffect(() => { if (selId !== null) void cargarTarifas(selId); }, [selId, cargarTarifas]);
  useEffect(() => { setNombre(sel?.nombre ?? ""); }, [sel?.id, sel?.nombre]);

  async function crear(e: FormEvent) {
    e.preventDefault();
    setError(null); setAviso(null);
    try {
      const j = await crearJuego({ nombre: nuevoNombre, precio_adulto: Number(nuevoPrecio) });
      setNuevo(false); setNuevoNombre(""); setNuevoPrecio("");
      setAviso(`Juego «${j.nombre}» creado con sus 4 categorías. Ajusta los precios si hace falta.`);
      await cargarJuegos(j.id);
      await cargarTarifas(j.id);
    } catch (err) { setError(mensajeError(err)); }
  }

  async function guardarJuego(activo: boolean) {
    if (!sel) return;
    setError(null); setAviso(null);
    try {
      await actualizarJuego(sel.id, nombre, activo);
      setAviso(activo === sel.activo ? "Nombre actualizado." : activo ? `«${nombre}» ahora está disponible para la venta.` : `«${nombre}» ya no se vende (las entradas ya vendidas siguen valiendo).`);
      await cargarJuegos();
    } catch (err) { setError(mensajeError(err)); }
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-bold">Juegos y tarifas</h2>
        <button className="btn" onClick={() => { setNuevo(!nuevo); setAviso(null); }}>+ Nuevo juego</button>
      </div>
      {aviso && <p className="rounded bg-green-50 p-2 text-sm text-green-800">{aviso}</p>}
      {error && <p className="rounded bg-red-50 p-2 text-sm text-red-700">{error}</p>}

      {nuevo && (
        <form onSubmit={crear} className="card space-y-3 border-marca">
          <h3 className="font-bold">Nuevo juego</h3>
          <div className="flex flex-wrap gap-3">
            <label className="block text-xs">Nombre
              <input className="input w-56" value={nuevoNombre} onChange={(e) => setNuevoNombre(e.target.value)} required maxLength={80} /></label>
            <label className="block text-xs">Precio del adulto (S/)
              <input className="input w-36" type="number" min={0} step="0.01" value={nuevoPrecio} onChange={(e) => setNuevoPrecio(e.target.value)} required /></label>
          </div>
          <p className="text-xs text-slate-500">Se crean 4 categorías: infante (gratis), niño (75 % del adulto), adulto y adulto mayor (50 %). Después puedes editar cada una.</p>
          <div className="flex gap-2"><button className="btn">Crear juego</button><button type="button" className="btn-sec" onClick={() => setNuevo(false)}>Cancelar</button></div>
        </form>
      )}

      <div className="grid gap-4 md:grid-cols-4">
        <section className="card md:col-span-1">
          <h3 className="mb-2 font-bold">Juegos</h3>
          <ul className="space-y-1">
            {juegos.map((j) => (
              <li key={j.id}>
                <button onClick={() => { setSelId(j.id); setAviso(null); setError(null); }}
                  className={`flex w-full items-center justify-between rounded px-2 py-2 text-left text-sm ${j.id === selId ? "bg-marca text-white" : "hover:bg-slate-100"}`}>
                  <span>{j.nombre}</span>
                  {!j.activo && <span className="rounded bg-slate-200 px-1 text-xs text-slate-600">inactivo</span>}
                </button>
              </li>
            ))}
          </ul>
        </section>

        <section className="card md:col-span-3">
          {!sel ? <p className="text-slate-500">Selecciona un juego.</p> : (
            <>
              <div className="mb-3 flex flex-wrap items-end gap-2">
                <label className="block text-xs">Nombre del juego
                  <input className="input w-56" value={nombre} onChange={(e) => setNombre(e.target.value)} maxLength={80} /></label>
                <button className="btn-sec" disabled={nombre.trim() === sel.nombre} onClick={() => void guardarJuego(sel.activo ?? true)}>Guardar nombre</button>
                <button className={sel.activo ? "rounded border border-red-600 px-4 py-2 text-sm font-semibold text-red-700 hover:bg-red-50" : "btn"}
                  onClick={() => void guardarJuego(!(sel.activo ?? true))}>{sel.activo ? "Desactivar juego" : "Activar juego"}</button>
              </div>

              <h3 className="mb-1 font-bold">Tarifas de {sel.nombre}</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead><tr className="text-left text-xs uppercase text-slate-500">
                    <th>Categoría</th><th>Edad mín.</th><th>Edad máx.</th><th>Precio (S/)</th><th className="text-center">Activa</th><th></th>
                  </tr></thead>
                  <tbody>
                    {tarifas.map((t) => (
                      <FilaTarifa key={`${t.id}-${t.categoria}-${t.edad_min}-${t.edad_max}-${t.precio}-${t.activa}`} tarifa={t}
                        onGuardar={async (d) => { await actualizarTarifa(t.id, d); setAviso(`Tarifa «${d.categoria}» de ${sel.nombre} actualizada.`); await cargarTarifas(sel.id); }} />
                    ))}
                  </tbody>
                </table>
              </div>
              <NuevaTarifa onCrear={async (d) => { await crearTarifa(sel.id, d); setAviso(`Categoría «${d.categoria}» agregada a ${sel.nombre}.`); await cargarTarifas(sel.id); }} />
              <p className="mt-3 text-xs text-slate-500">
                Las tarifas son propias de cada juego. En un mismo juego, dos tarifas activas no pueden cruzar sus edades. Cambiar un precio
                no afecta a las entradas ya vendidas (cada entrada guarda el precio que pagó).
              </p>
            </>
          )}
        </section>
      </div>
    </div>
  );
}
