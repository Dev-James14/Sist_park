import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import type { Rol } from "../types";

const MENU: { ruta: string; texto: string; roles: Rol[] }[] = [
  { ruta: "/taquilla", texto: "Taquilla", roles: ["taquillero"] },
  { ruta: "/escaner", texto: "Escáner", roles: ["operador"] },
  { ruta: "/dashboard", texto: "Dashboard", roles: ["admin", "supervisor"] },
  { ruta: "/anulaciones", texto: "Anular entradas", roles: ["supervisor"] },
  { ruta: "/juegos", texto: "Juegos y tarifas", roles: ["admin"] },
  { ruta: "/usuarios", texto: "Usuarios", roles: ["admin"] },
];

export default function Layout() {
  const { usuario, salir } = useAuth();
  const navigate = useNavigate();
  if (!usuario) return null;
  return (
    <div className="min-h-screen">
      <header className="flex items-center gap-6 bg-marca-oscuro px-4 py-3 text-white">
        <strong>Pleyling Park</strong>
        <nav className="flex gap-4 text-sm">
          {MENU.filter((m) => m.roles.includes(usuario.rol)).map((m) => (
            <NavLink key={m.ruta} to={m.ruta} className={({ isActive }) => (isActive ? "border-b-2 border-yellow-300" : "opacity-80")}>
              {m.texto}
            </NavLink>
          ))}
        </nav>
        <span className="ml-auto text-xs">{usuario.nombre} · {usuario.rol}</span>
        <button className="text-xs underline" onClick={() => { salir(); navigate("/login"); }}>Salir</button>
      </header>
      <main className="mx-auto max-w-5xl p-4"><Outlet /></main>
    </div>
  );
}
