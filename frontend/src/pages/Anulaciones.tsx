import { useCallback, useEffect, useState } from "react";
import { anularEntrada, getEntradas } from "../api/endpoints";
import type { EntradaResumen } from "../types";
import { fechaHora, mensajeError, soles } from "../utils/format";

const ESTILO_ESTADO: Record<string, string> = {
  activa: "bg-green-100 text-green-800", usada: "bg-slate-200 text-slate-700", anulada: "bg-red-100 text-red-800",
};

export default function Anulaciones() {
  const [q, setQ] = useState("");
  const [filas, setFilas] = useState<EntradaResumen[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);

  const buscar = useCallback(async (texto: string) => {
    try { setFilas(await getEntradas(texto)); setError(null); } catch (e) { setError(mensajeError(e)); }
  }, []);

  // Busca mientras se escribe (con una pequeña espera para no consultar en cada tecla)
  useEffect(() => {
    const t = setTimeout(() => void buscar(q), 250);
    return () => clearTimeout(t);
  }, [q, buscar]);

  async function anular(e: EntradaResumen) {
    if (!window.confirm(`¿Anular la entrada ${e.codigo} (${e.juego}, ${soles(e.precio_pagado)})?\nEsta acción no se puede deshacer.`)) return;
    setAviso(null);
    try {
      await anularEntrada(e.id);
      setAviso(`Entrada ${e.codigo} anulada. Ya no se podrá usar y no cuenta en los ingresos.`);
      await buscar(q);
    } catch (err) { setError(mensajeError(err)); }
  }

  return (
    <div className="space-y-4">
      <h2 className="text-lg font-bold">Anulación de entradas</h2>
      <section className="card space-y-3">
        <label className="block text-xs">Código de la entrada (los primeros caracteres bastan; vacío = las más recientes)
          <input className="input font-mono text-lg uppercase tracking-widest" value={q} maxLength={8}
                 onChange={(e) => setQ(e.target.value)} placeholder="3F8A2C1E" />
        </label>
        {aviso && <p className="rounded bg-green-50 p-2 text-sm text-green-800">{aviso}</p>}
        {error && <p className="rounded bg-red-50 p-2 text-sm text-red-700">{error}</p>}
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead><tr className="text-left text-xs uppercase text-slate-500">
              <th className="py-1">Código</th><th>Juego</th><th>Categoría</th><th>Precio</th><th>Vendida</th><th>Taquillero</th><th>Estado</th><th></th>
            </tr></thead>
            <tbody>
              {filas.map((e) => (
                <tr key={e.id} className="border-t">
                  <td className="py-2 font-mono font-bold">{e.codigo}</td>
                  <td>{e.juego}</td>
                  <td>{e.categoria} · {e.edad_visitante} años</td>
                  <td>{soles(e.precio_pagado)}</td>
                  <td>{fechaHora(e.creada_en)}</td>
                  <td>{e.taquillero}</td>
                  <td><span className={`rounded px-2 py-0.5 text-xs font-semibold ${ESTILO_ESTADO[e.estado] ?? ""}`}>{e.estado}</span>
                    {e.usada_en && <span className="block text-xs text-slate-400">usada {fechaHora(e.usada_en)}</span>}</td>
                  <td>{e.estado === "activa" && <button className="rounded border border-red-600 px-3 py-1 text-red-700 hover:bg-red-50" onClick={() => void anular(e)}>Anular</button>}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {filas.length === 0 && <p className="py-4 text-center text-sm text-slate-500">No se encontraron entradas.</p>}
        </div>
        <p className="text-xs text-slate-500">Solo se pueden anular entradas que aún no se usaron. Una entrada usada o ya anulada no admite cambios.</p>
      </section>
    </div>
  );
}
