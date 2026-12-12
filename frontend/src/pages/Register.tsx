import { FormEvent, useState } from "react";
import { api, errorText } from "../api";

export default function Register() {
  const [login, setLogin] = useState("");
  const [password, setPassword] = useState("");
  const [status, setStatus] = useState<{ ok: boolean; text: string } | null>(null);

  const rules = [
    { ok: password.length >= 8, text: "не менее 8 символов" },
    { ok: /[A-Z]/.test(password), text: "заглавная буква" },
    { ok: /[a-z]/.test(password), text: "строчная буква" },
    { ok: /\d/.test(password), text: "цифра" },
    { ok: /[^A-Za-z0-9]/.test(password), text: "специальный символ" },
  ];

  async function submit(e: FormEvent) {
    e.preventDefault();
    const r = await api("POST", "/register", { login, password });
    setStatus({ ok: r.ok, text: r.ok ? `${r.status} · ${r.data.message}` : `${r.status} · ${errorText(r)}` });
    if (r.ok) setPassword("");
  }

  return (
    <div className="card narrow">
      <h2>Регистрация</h2>
      <form onSubmit={submit}>
        <input placeholder="Логин" value={login} onChange={(e) => setLogin(e.target.value)} autoComplete="username" />
        <input type="password" placeholder="Пароль" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" />
        <ul className="rules">
          {rules.map((r) => (
            <li key={r.text} className={r.ok ? "ok" : ""}>{r.ok ? "✔" : "○"} {r.text}</li>
          ))}
        </ul>
        <button type="submit" className="primary">Зарегистрироваться</button>
      </form>
      {status && <div className={`notice ${status.ok ? "good" : "bad"}`}>{status.ok ? "✅" : "❌"} {status.text}</div>}
    </div>
  );
}
