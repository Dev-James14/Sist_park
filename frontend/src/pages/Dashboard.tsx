import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { getResumen } from "../api/endpoints";
import type { Resumen } from "../types";
import { ordenarClaves, soles } from "../utils/format";

export default function Dashboard() {
  const [resumen, setResumen] = useState<Resumen | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { getResumen(7).then(setResumen).catch((e: Error) => setError(e.message)); }, []);

  if (error) return <p className="text-red-600">{error}</p>;
  if (!resumen) return <p>Cargando...</p>;

  const porDia = ordenarClaves(resumen.ingresos_por_dia).map(([dia, v]) => ({ dia: dia.slice(5), ingresos: Number(v) }));
  const porHora = ordenarClaves(resumen.afluencia_por_hora).map(([h, n]) => ({ hora: `${h}h`, entradas: n }));
  const porCategoria = Object.entries(resumen.ventas_por_categoria);

  return (
    <div className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="card"><p className="text-xs text-slate-500">Ingresos (7 días)</p><p className="text-2xl font-bold">{soles(resumen.total_ingresos)}</p></div>
        <div className="card"><p className="text-xs text-slate-500">Entradas vendidas</p><p className="text-2xl font-bold">{resumen.entradas_vendidas}</p></div>
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        <section className="card"><h3 className="mb-2 font-bold">Ingresos por día</h3>
          <ResponsiveContainer width="100%" height={220}><BarChart data={porDia}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="dia" /><YAxis /><Tooltip /><Bar dataKey="ingresos" fill="#2E5597" /></BarChart></ResponsiveContainer></section>
        <section className="card"><h3 className="mb-2 font-bold">Afluencia por hora</h3>
          <ResponsiveContainer width="100%" height={220}><BarChart data={porHora}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="hora" /><YAxis allowDecimals={false} /><Tooltip /><Bar dataKey="entradas" fill="#2F855A" /></BarChart></ResponsiveContainer></section>
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        <section className="card"><h3 className="mb-2 font-bold">Entradas por categoría</h3>
          <ul className="text-sm">{porCategoria.map(([c, n]) => <li key={c} className="flex justify-between"><span>{c}</span><span>{n}</span></li>)}</ul></section>
        <section className="card"><h3 className="mb-2 font-bold">Ingresos por juego</h3>
          <ul className="text-sm">{Object.entries(resumen.ingresos_por_juego).map(([j, v]) => <li key={j} className="flex justify-between"><span>{j}</span><span>{soles(v)}</span></li>)}</ul></section>
        <section className="card"><h3 className="mb-2 font-bold">Ingresos por taquillero</h3>
          <ul className="text-sm">{Object.entries(resumen.ingresos_por_taquillero).map(([t, v]) => <li key={t} className="flex justify-between"><span>{t}</span><span>{soles(v)}</span></li>)}</ul></section>
      </div>
    </div>
  );
}
