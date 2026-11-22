import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";

export default function Login() {
  const { entrar } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  async function enviar(e: FormEvent) {
    e.preventDefault();
    setEnviando(true);
    setError(null);
    try {
      await entrar(email, password);
      navigate("/", { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo iniciar sesión");
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center">
      <form onSubmit={enviar} className="card w-80 space-y-3">
        <h1 className="text-center text-xl font-bold text-marca-oscuro">Pleyling Park</h1>
        <p className="text-center text-xs text-slate-500">Sistema de gestión de entradas</p>
        <label className="block text-xs">Correo<input className="input" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required /></label>
        <label className="block text-xs">Contraseña<input className="input" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required /></label>
        {error && <p className="text-sm text-red-600">{error}</p>}
        <button className="btn w-full" disabled={enviando}>{enviando ? "Entrando..." : "Iniciar sesión"}</button>
      </form>
    </div>
  );
}
