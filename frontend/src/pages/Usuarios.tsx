import { useCallback, useEffect, useState, type FormEvent } from "react";
import { actualizarUsuario, cambiarPassword, crearUsuario, getJuegos, getRoles, getUsuarios } from "../api/endpoints";
import { useAuth } from "../hooks/useAuth";
import type { Juego, Rol, RolInfo, Usuario } from "../types";
import { ETIQUETA_PERMISO, ETIQUETA_ROL } from "../utils/format";

type Panel = { tipo: "crear" } | { tipo: "editar"; usuario: Usuario } | { tipo: "password"; usuario: Usuario } | null;

interface Datos {
  nombre: string; email: string; password: string; rol: Rol; activo: boolean;
  puesto: string | null; juego_asignado_id: number | null;
}

const mensaje = (e: unknown): string => (e instanceof Error ? e.message : "Ocurrió un error");

// ------------------------------------------------------------------ formulario crear / editar
function FormUsuario({ inicial, roles, juegos, onGuardar, onCancelar }: {
  inicial?: Usuario; roles: RolInfo[]; juegos: Juego[];
  onGuardar: (d: Datos) => Promise<void>; onCancelar: () => void;
}) {
  const editando = inicial !== undefined;
  const [nombre, setNombre] = useState(inicial?.nombre ?? "");
  const [email, setEmail] = useState(inicial?.email ?? "");
  const [password, setPassword] = useState("");
  const [rol, setRol] = useState<Rol>(inicial?.rol ?? "taquillero");
  const [puesto, setPuesto] = useState(inicial?.puesto ?? "");
  const [juegoId, setJuegoId] = useState<string>(inicial?.juego_asignado_id ? String(inicial.juego_asignado_id) : "");
  const [activo, setActivo] = useState(inicial?.activo ?? true);
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  const permisos = roles.find((r) => r.nombre === rol)?.permisos ?? [];

  async function enviar(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setEnviando(true);
    try {
      await onGuardar({
        nombre, email, password, rol, activo,
        puesto: rol === "taquillero" && puesto.trim() ? puesto.trim() : null,
        juego_asignado_id: rol === "operador" && juegoId ? Number(juegoId) : null,
      });
    } catch (err) {
      setError(mensaje(err));
      setEnviando(false);
    }
  }

  return (
    <form onSubmit={enviar} className="card mb-4 space-y-3 border-marca">
      <h3 className="font-bold">{editando ? `Editar a ${inicial.nombre}` : "Nuevo usuario"}</h3>
      <div className="grid gap-3 sm:grid-cols-2">
        <label className="block text-xs">Nombre completo
          <input className="input" value={nombre} onChange={(e) => setNombre(e.target.value)} required maxLength={100} /></label>
        <label className="block text-xs">Correo
          <input className="input" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required maxLength={120} /></label>
        {!editando && (
          <label className="block text-xs">Contraseña inicial (mínimo 8 caracteres)
            <input className="input" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8} /></label>
        )}
        <label className="block text-xs">Rol
          <select className="input" value={rol} onChange={(e) => setRol(e.target.value as Rol)}>
            {roles.map((r) => <option key={r.nombre} value={r.nombre}>{ETIQUETA_ROL[r.nombre] ?? r.nombre}</option>)}
          </select></label>
        {rol === "taquillero" && (
          <label className="block text-xs">Puesto de taquilla (opcional)
            <input className="input" value={puesto} onChange={(e) => setPuesto(e.target.value)} maxLength={40} placeholder="Caseta 1" /></label>
        )}
        {rol === "operador" && (
          <label className="block text-xs">Juego asignado
            <select className="input" value={juegoId} onChange={(e) => setJuegoId(e.target.value)} required>
              <option value="">Selecciona un juego...</option>
              {juegos.map((j) => <option key={j.id} value={j.id}>{j.nombre}</option>)}
            </select></label>
        )}
      </div>
      <p className="rounded bg-slate-50 p-2 text-xs text-slate-600">
        <b>Con este rol podrá:</b> {permisos.length ? permisos.map((p) => ETIQUETA_PERMISO[p] ?? p).join(" · ") : "—"}
      </p>
      {editando && (
        <label className="block text-xs"><input type="checkbox" checked={activo} onChange={(e) => setActivo(e.target.checked)} /> Cuenta activa (si la desmarcas, no podrá entrar al sistema)</label>
      )}
      {error && <p className="rounded bg-red-50 p-2 text-sm text-red-700">{error}</p>}
      <div className="flex gap-2">
        <button className="btn" disabled={enviando}>{enviando ? "Guardando..." : editando ? "Guardar cambios" : "Crear usuario"}</button>
        <button type="button" className="btn-sec" onClick={onCancelar}>Cancelar</button>
      </div>
    </form>
  );
}

// ------------------------------------------------------------------ formulario contraseña
function FormPassword({ usuario, onGuardar, onCancelar }: {
  usuario: Usuario; onGuardar: (pw: string) => Promise<void>; onCancelar: () => void;
}) {
  const [pw, setPw] = useState("");
  const [pw2, setPw2] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  async function enviar(e: FormEvent) {
    e.preventDefault();
    if (pw !== pw2) { setError("Las contraseñas no coinciden"); return; }
    setError(null);
    setEnviando(true);
    try { await onGuardar(pw); } catch (err) { setError(mensaje(err)); setEnviando(false); }
  }

  return (
    <form onSubmit={enviar} className="card mb-4 space-y-3 border-marca">
      <h3 className="font-bold">Nueva contraseña para {usuario.nombre}</h3>
      <div className="grid gap-3 sm:grid-cols-2">
        <label className="block text-xs">Nueva contraseña (mínimo 8 caracteres)
          <input className="input" type="password" value={pw} onChange={(e) => setPw(e.target.value)} required minLength={8} /></label>
        <label className="block text-xs">Repetir contraseña
          <input className="input" type="password" value={pw2} onChange={(e) => setPw2(e.target.value)} required minLength={8} /></label>
      </div>
      {error && <p className="rounded bg-red-50 p-2 text-sm text-red-700">{error}</p>}
      <div className="flex gap-2">
        <button className="btn" disabled={enviando}>{enviando ? "Guardando..." : "Cambiar contraseña"}</button>
        <button type="button" className="btn-sec" onClick={onCancelar}>Cancelar</button>
      </div>
    </form>
  );
}

// ------------------------------------------------------------------ pantalla
export default function Usuarios() {
  const { usuario: yo } = useAuth();
  const [usuarios, setUsuarios] = useState<Usuario[]>([]);
  const [roles, setRoles] = useState<RolInfo[]>([]);
  const [juegos, setJuegos] = useState<Juego[]>([]);
  const [panel, setPanel] = useState<Panel>(null);
  const [error, setError] = useState<string | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);

  const cargar = useCallback(async () => {
    try {
      const [u, r, j] = await Promise.all([getUsuarios(), getRoles(), getJuegos()]);
      setUsuarios(u); setRoles(r); setJuegos(j);
    } catch (e) { setError(mensaje(e)); }
  }, []);
  useEffect(() => { void cargar(); }, [cargar]);

  const terminar = async (texto: string) => { setPanel(null); setError(null); setAviso(texto); await cargar(); };

  async function alternarActivo(u: Usuario) {
    setAviso(null);
    try {
      await actualizarUsuario(u.id, {
        nombre: u.nombre, email: u.email, rol: u.rol, activo: !u.activo,
        puesto: u.puesto ?? null, juego_asignado_id: u.juego_asignado_id ?? null,
      });
      await terminar(`${u.nombre} ahora está ${u.activo ? "desactivado" : "activo"}.`);
    } catch (e) { setError(mensaje(e)); }
  }

  const detalle = (u: Usuario): string =>
    u.rol === "taquillero" ? u.puesto ?? "—" : u.rol === "operador" ? juegos.find((j) => j.id === u.juego_asignado_id)?.nombre ?? "—" : "—";

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-bold">Administración de usuarios</h2>
        <button className="btn" onClick={() => { setAviso(null); setPanel({ tipo: "crear" }); }}>+ Nuevo usuario</button>
      </div>

      {aviso && <p className="rounded bg-green-50 p-2 text-sm text-green-800">{aviso}</p>}
      {error && <p className="rounded bg-red-50 p-2 text-sm text-red-700">{error}</p>}

      {panel?.tipo === "crear" && (
        <FormUsuario roles={roles} juegos={juegos} onCancelar={() => setPanel(null)}
          onGuardar={async (d) => {
            await crearUsuario({ nombre: d.nombre, email: d.email, password: d.password, rol: d.rol, puesto: d.puesto, juego_asignado_id: d.juego_asignado_id });
            await terminar(`Usuario ${d.nombre} creado.`);
          }} />
      )}
      {panel?.tipo === "editar" && (
        <FormUsuario inicial={panel.usuario} roles={roles} juegos={juegos} onCancelar={() => setPanel(null)}
          onGuardar={async (d) => {
            await actualizarUsuario(panel.usuario.id, { nombre: d.nombre, email: d.email, rol: d.rol, activo: d.activo, puesto: d.puesto, juego_asignado_id: d.juego_asignado_id });
            await terminar(`Cambios guardados para ${d.nombre}.`);
          }} />
      )}
      {panel?.tipo === "password" && (
        <FormPassword usuario={panel.usuario} onCancelar={() => setPanel(null)}
          onGuardar={async (pw) => { await cambiarPassword(panel.usuario.id, pw); await terminar(`Contraseña de ${panel.usuario.nombre} actualizada.`); }} />
      )}

      <section className="card overflow-x-auto">
        <table className="w-full text-sm">
          <thead><tr className="text-left text-xs uppercase text-slate-500">
            <th className="py-1">Nombre</th><th>Correo</th><th>Rol</th><th>Puesto / juego</th><th>Estado</th><th>Acciones</th>
          </tr></thead>
          <tbody>
            {usuarios.map((u) => (
              <tr key={u.id} className={`border-t ${u.activo ? "" : "text-slate-400"}`}>
                <td className="py-2">{u.nombre}{u.id === yo?.id && <span className="ml-1 text-xs text-marca">(tú)</span>}</td>
                <td>{u.email}</td>
                <td>{ETIQUETA_ROL[u.rol] ?? u.rol}</td>
                <td>{detalle(u)}</td>
                <td>{u.activo ? "Activo" : "Inactivo"}</td>
                <td className="space-x-3 whitespace-nowrap">
                  <button className="text-marca underline" onClick={() => { setAviso(null); setPanel({ tipo: "editar", usuario: u }); }}>Editar</button>
                  <button className="text-marca underline" onClick={() => { setAviso(null); setPanel({ tipo: "password", usuario: u }); }}>Contraseña</button>
                  <button className="text-marca underline disabled:cursor-not-allowed disabled:opacity-40" disabled={u.id === yo?.id}
                    title={u.id === yo?.id ? "No puedes desactivar tu propia cuenta" : ""} onClick={() => void alternarActivo(u)}>
                    {u.activo ? "Desactivar" : "Activar"}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="card overflow-x-auto">
        <h3 className="mb-2 font-bold">Qué puede hacer cada rol</h3>
        <table className="w-full text-sm">
          <thead><tr className="text-left text-xs uppercase text-slate-500">
            <th className="py-1">Permiso</th>{roles.map((r) => <th key={r.nombre} className="text-center">{ETIQUETA_ROL[r.nombre] ?? r.nombre}</th>)}
          </tr></thead>
          <tbody>
            {Object.entries(ETIQUETA_PERMISO).map(([clave, texto]) => (
              <tr key={clave} className="border-t">
                <td className="py-1">{texto}</td>
                {roles.map((r) => <td key={r.nombre} className="text-center">{r.permisos.includes(clave) ? "Sí" : "—"}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
        <p className="mt-2 text-xs text-slate-500">Los permisos de cada rol vienen definidos por el sistema; aquí solo se asigna el rol a cada persona.</p>
      </section>
    </div>
  );
}
