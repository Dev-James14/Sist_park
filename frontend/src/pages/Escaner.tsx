import { Html5Qrcode } from "html5-qrcode";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { getJuegos, getRecientes, validarQr } from "../api/endpoints";
import { useAuth } from "../hooks/useAuth";
import type { Escaneo, EscaneoReciente, Juego, ResultadoValidacion } from "../types";
import { horaConSegundos, mensajeError, motivoLegible, vigenciaLegible } from "../utils/format";

const IGNORAR_MISMO_QR_MS = 5000;   // la cámara sigue viendo el QR: no lo valides otra vez al instante
const MAX_HISTORIAL = 50;

// Código que se muestra si el servidor no lo devolvió (QR que no es del parque)
const codigoDe = (texto: string): string => texto.trim().replace(/-/g, "").slice(0, 8).toUpperCase() || "—";

const desdeServidor = (r: EscaneoReciente, i: number): Escaneo => ({
  clave: `srv-${i}-${r.hora}`, codigo: r.codigo ?? "—", aceptada: r.aceptada, motivo: r.motivo,
  categoria: r.categoria, edad: r.edad_visitante, juego: r.juego, hora: r.hora, valido_hasta: null, juegoEntrada: null,
});

export default function Escaner() {
  const { usuario } = useAuth();
  const juegoFijo = usuario?.juego_asignado_id ?? null;          // el operador solo valida en SU juego
  const [juegos, setJuegos] = useState<Juego[]>([]);
  const [juegoId, setJuegoId] = useState<number | null>(juegoFijo);
  const [ultimo, setUltimo] = useState<Escaneo | null>(null);
  const [historial, setHistorial] = useState<Escaneo[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [soloRechazadas, setSoloRechazadas] = useState(false);

  const ocupado = useRef(false);
  const contador = useRef(0);
  const ultimoLeido = useRef<{ texto: string; t: number }>({ texto: "", t: 0 });
  const juegoRef = useRef<number | null>(null);
  const juegosRef = useRef<Juego[]>([]);
  // para el control del sonido
  const audioRef = useRef<AudioContext | null>(null);
  const activarSonido = () => {
    if (!audioRef.current) {
      audioRef.current = new AudioContext();
    }

    if (audioRef.current.state === "suspended") {
      audioRef.current.resume();
    }
  };
  const reproducirPitido = (aceptada: boolean) => {
    const audio = audioRef.current;

    if (!audio || audio.state !== "running") return;

    const oscilador = audio.createOscillator();
    const volumen = audio.createGain();

    oscilador.connect(volumen);
    volumen.connect(audio.destination);

    oscilador.type = "sine";

    // Frecuencia diferente según el resultado
    oscilador.frequency.value = aceptada ? 880 : 300;

    volumen.gain.setValueAtTime(0.3, audio.currentTime);
    volumen.gain.exponentialRampToValueAtTime(
      0.001,
      audio.currentTime + 0.25
    );

    oscilador.start();
    oscilador.stop(audio.currentTime + 0.25);
  };
  juegoRef.current = juegoId;
  juegosRef.current = juegos;

  useEffect(() => {
    getJuegos().then((j) => { setJuegos(j); setJuegoId((actual) => actual ?? j[0]?.id ?? null); }).catch((e) => setError(mensajeError(e)));
    getRecientes(30).then((r) => setHistorial(r.map(desdeServidor))).catch(() => undefined);
  }, []);

  const nombreJuego = juegos.find((j) => j.id === juegoId)?.nombre ?? "—";

  const registrar = useCallback((r: ResultadoValidacion, texto: string) => {
    const juego = juegosRef.current.find((j) => j.id === juegoRef.current)?.nombre ?? "—";
    const escaneo: Escaneo = {
      clave: `loc-${++contador.current}`, codigo: r.codigo ?? codigoDe(texto), aceptada: r.aceptada, motivo: r.motivo,
      categoria: r.categoria, edad: r.edad_visitante, juego, hora: new Date().toISOString(), valido_hasta: r.valido_hasta,
      juegoEntrada: r.juego_entrada,
    };
    setUltimo(escaneo);
    setHistorial((h) => [escaneo, ...h].slice(0, MAX_HISTORIAL));
    navigator.vibrate?.(r.aceptada ? 80 : [120, 60, 120]);
    reproducirPitido(r.aceptada);
  }, []);

  const alLeer = useCallback(async (texto: string) => {
    const ahora = Date.now();
    if (ocupado.current || juegoRef.current === null) return;
    if (ultimoLeido.current.texto === texto && ahora - ultimoLeido.current.t < IGNORAR_MISMO_QR_MS) return;
    ultimoLeido.current = { texto, t: ahora };
    ocupado.current = true;
    try {
      registrar(await validarQr(texto, juegoRef.current), texto);
      setError(null);
    } catch (e) {
      setError(mensajeError(e));
    } finally {
      ocupado.current = false;
    }
  }, [registrar]);

  useEffect(() => {
    const lector = new Html5Qrcode("lector");
    // La cámara solo funciona en HTTPS o en localhost
    lector.start({ facingMode: "environment" }, { fps: 10, qrbox: 250 }, alLeer, undefined)
      .catch((e) => setError(`No se pudo abrir la cámara: ${String(e)}`));
    return () => { if (lector.isScanning) lector.stop().catch(() => undefined); };
  }, [alLeer]);

  const totales = useMemo(() => ({
    aceptadas: historial.filter((h) => h.aceptada).length,
    rechazadas: historial.filter((h) => !h.aceptada).length,
  }), [historial]);
  const visibles = soloRechazadas ? historial.filter((h) => !h.aceptada) : historial;

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      {/* ---- Cámara ---- */}
      <section className="card space-y-3">
        {juegoFijo !== null ? (
          <div className="rounded bg-marca-oscuro p-3 text-center text-white">
            <p className="text-xs uppercase tracking-wide opacity-80">Validando entradas de</p>
            <p className="text-2xl font-bold">{nombreJuego}</p>
          </div>
        ) : (
          <label className="block text-xs">Juego donde estás validando
            <select className="input" value={juegoId ?? ""} onChange={(e) => setJuegoId(Number(e.target.value))}>
              {juegos.map((j) => <option key={j.id} value={j.id}>{j.nombre}</option>)}
            </select>
          </label>
        )}
        <div id="lector" className="overflow-hidden rounded bg-black" />
        <button
          type="button"
          onClick={activarSonido}
          className="w-full rounded-lg bg-blue-600 px-4 py-3 font-semibold text-white hover:bg-blue-700"
        >
          Activar sonido del escáner
        </button>
        <p className="text-xs text-slate-500">Solo entran las entradas vendidas para este juego. El mismo código no se vuelve a leer durante 5 segundos.</p>
        {error && <p className="rounded bg-red-50 p-2 text-sm text-red-700">{error}</p>}
      </section>

      <div className="space-y-4">
        {/* ---- Último resultado ---- */}
        <section className={`card border-4 text-center ${!ultimo ? "border-slate-200" : ultimo.aceptada ? "border-green-600 bg-green-50" : "border-red-600 bg-red-50"}`}>
          {!ultimo ? (
            <p className="py-8 text-slate-500">Esperando un código QR...</p>
          ) : (
            <>
              <p className="text-xs uppercase tracking-wide text-slate-500">Código de la entrada</p>
              <p className="font-mono text-5xl font-extrabold tracking-widest">{ultimo.codigo}</p>
              <p className={`mt-2 text-3xl font-bold ${ultimo.aceptada ? "text-green-700" : "text-red-700"}`}>
                {ultimo.aceptada ? "✔ ACEPTADA" : "✖ RECHAZADA"}
              </p>
              <p className="text-base">{motivoLegible(ultimo.motivo, ultimo.juegoEntrada)}</p>
              <p className="mt-1 text-sm text-slate-600">
                {[ultimo.categoria, ultimo.edad !== null ? `${ultimo.edad} años` : null, ultimo.juego].filter(Boolean).join(" · ")}
                {ultimo.valido_hasta && ` · válida ${vigenciaLegible(ultimo.valido_hasta)}`}
              </p>
            </>
          )}
        </section>

        {/* ---- Pila de escaneos ---- */}
        <section className="card">
          <div className="mb-2 flex items-center justify-between">
            <h3 className="font-bold">Historial de escaneos</h3>
            <div className="flex gap-2 text-xs">
              <span className="rounded bg-green-100 px-2 py-1 text-green-800">{totales.aceptadas} aceptadas</span>
              <span className="rounded bg-red-100 px-2 py-1 text-red-800">{totales.rechazadas} rechazadas</span>
            </div>
          </div>
          <label className="mb-2 block text-xs"><input type="checkbox" checked={soloRechazadas} onChange={(e) => setSoloRechazadas(e.target.checked)} /> Mostrar solo rechazadas</label>
          {visibles.length === 0 ? (
            <p className="py-4 text-center text-sm text-slate-500">Todavía no hay escaneos.</p>
          ) : (
            <ul className="max-h-96 divide-y overflow-y-auto">
              {visibles.map((h) => (
                <li key={h.clave} className={`flex items-center gap-3 border-l-4 py-2 pl-3 ${h.aceptada ? "border-green-600" : "border-red-600"}`}>
                  <span className="font-mono text-lg font-bold">{h.codigo}</span>
                  <span className={`rounded px-2 py-0.5 text-xs font-semibold text-white ${h.aceptada ? "bg-green-600" : "bg-red-600"}`}>
                    {h.aceptada ? "ACEPTADA" : "RECHAZADA"}
                  </span>
                  <span className="flex-1 text-sm text-slate-600">
                    {h.aceptada ? [h.categoria, h.edad !== null ? `${h.edad} años` : null].filter(Boolean).join(" · ") : motivoLegible(h.motivo, h.juegoEntrada)}
                    <span className="block text-xs text-slate-400">{h.juego}</span>
                  </span>
                  <span className="text-xs text-slate-500">{horaConSegundos(h.hora)}</span>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
