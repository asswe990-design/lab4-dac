import { FormEvent, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, errorText, setSession } from "../api";

export default function Login() {
  const navigate = useNavigate();
  const [login, setLogin] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  async function submit(e: FormEvent) {
    e.preventDefault();
    const r = await api("POST", "/login", { login, password });
    if (r.ok) {
      setSession(r.data.access_token, r.data.login);
      navigate("/resources");
    } else {
      setError(`${r.status} · ${errorText(r)}`);
    }
  }

  return (
    <div className="card narrow">
      <h2>Вход</h2>
      <form onSubmit={submit}>
        <input placeholder="Логин" value={login} onChange={(e) => setLogin(e.target.value)} autoComplete="username" />
        <input type="password" placeholder="Пароль" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" />
        <button type="submit" className="primary">Войти</button>
      </form>
      {error && <div className="notice bad">❌ {error}</div>}
    </div>
  );
}
