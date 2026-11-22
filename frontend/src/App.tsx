import { Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import RutaProtegida from "./components/RutaProtegida";
import { useAuth } from "./hooks/useAuth";
import Dashboard from "./pages/Dashboard";
import Anulaciones from "./pages/Anulaciones";
import Escaner from "./pages/Escaner";
import Juegos from "./pages/Juegos";
import Login from "./pages/Login";
import Taquilla from "./pages/Taquilla";
import Usuarios from "./pages/Usuarios";
import type { Rol } from "./types";

const INICIO: Record<Rol, string> = { taquillero: "/taquilla", operador: "/escaner", supervisor: "/dashboard", admin: "/dashboard" };

function Inicio() {
  const { usuario } = useAuth();
  return <Navigate to={usuario ? INICIO[usuario.rol] : "/login"} replace />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route element={<RutaProtegida />}>
       <Route element={<Layout />}>
        <Route path="/" element={<Inicio />} />
        <Route element={<RutaProtegida roles={["taquillero"]} />}><Route path="/taquilla" element={<Taquilla />} /></Route>
        <Route element={<RutaProtegida roles={["operador"]} />}><Route path="/escaner" element={<Escaner />} /></Route>
        <Route element={<RutaProtegida roles={["admin", "supervisor"]} />}><Route path="/dashboard" element={<Dashboard />} /></Route>
        <Route element={<RutaProtegida roles={["supervisor"]} />}><Route path="/anulaciones" element={<Anulaciones />} /></Route>
        <Route element={<RutaProtegida roles={["admin"]} />}><Route path="/juegos" element={<Juegos />} /></Route>
        <Route element={<RutaProtegida roles={["admin"]} />}><Route path="/usuarios" element={<Usuarios />} /></Route>
       </Route>
      </Route>
    </Routes>
  );
}
