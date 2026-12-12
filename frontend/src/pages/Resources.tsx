import { FormEvent, useCallback, useEffect, useState } from "react";
import { api, errorText, getLogin } from "../api";

type Rights = { owner: boolean; read: boolean; update: boolean; delete: boolean };
type Item = { id: number; title: string; owner: string; rights: Rights };
type Perm = { login: string; read: boolean; update: boolean; delete: boolean };
type LogEntry = { time: string; status: number; text: string; who: string; action: string };

function rightsBadge(r: Rights) {
  if (r.owner) return <span className="badge owner">владелец</span>;
  const list = (["read", "update", "delete"] as const).filter((k) => r[k]);
  return list.length ? <span className="badge">{list.join(", ")}</span> : <span className="badge none">нет прав</span>;
}

export default function Resources() {
  const me = getLogin() ?? "";
  const [items, setItems] = useState<Item[]>([]);
  const [users, setUsers] = useState<string[]>([]);
  const [journal, setJournal] = useState<LogEntry[]>([]);
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [panel, setPanel] = useState<Item | null>(null);
  const [perms, setPerms] = useState<Perm[]>([]);
  const [target, setTarget] = useState("");
  const [flags, setFlags] = useState({ read: true, update: false, delete: false });

  const note = (status: number, action: string, text: string) =>
    setJournal((j) => [{ time: new Date().toLocaleTimeString(), status, who: me, action, text }, ...j]);

  const load = useCallback(async () => {
    const r = await api<Item[]>("GET", "/resources");
    if (r.ok) setItems(r.data);
    const u = await api<string[]>("GET", "/users");
    if (u.ok) setUsers(u.data.filter((x) => x !== me));
  }, [me]);

  useEffect(() => { load(); }, [load]);
  useEffect(() => { if (!target && users.length) setTarget(users[0]); }, [users, target]);

  async function loadPerms(id: number) {
    const r = await api<Perm[]>("GET", `/resources/${id}/permissions`);
    note(r.status, `permissions #${id}`, r.ok ? "✅ список прав получен" : `⛔ ${errorText(r)}`);
    if (r.ok) setPerms(r.data);
    return r;
  }

  async function create(e: FormEvent) {
    e.preventDefault();
    const r = await api("POST", "/resources", { title, content });
    note(r.status, "create", r.ok ? `✅ ресурс «${title}» создан` : `⛔ ${errorText(r)}`);
    if (r.ok) { setTitle(""); setContent(""); load(); }
  }

  async function read(it: Item) {
    const r = await api("GET", `/resources/${it.id}`);
    note(r.status, `read #${it.id}`, r.ok ? `✅ содержимое: «${r.data.content}»` : `⛔ ${errorText(r)}`);
  }

  async function edit(it: Item) {
    const next = window.prompt("Новое содержимое", "") ?? "";
    const r = await api("PUT", `/resources/${it.id}`, { title: it.title, content: next });
    note(r.status, `update #${it.id}`, r.ok ? "✅ ресурс изменён" : `⛔ ${errorText(r)}`);
  }

  async function remove(it: Item) {
    const r = await api("DELETE", `/resources/${it.id}`);
    note(r.status, `delete #${it.id}`, r.ok ? "✅ ресурс удалён" : `⛔ ${errorText(r)}`);
    if (r.ok) { load(); if (panel?.id === it.id) setPanel(null); }
  }

  async function openPanel(it: Item) {
    const r = await loadPerms(it.id);
    if (r.ok) setPanel(it);
  }

  async function grant() {
    if (!panel || !target) return;
    const r = await api("PUT", `/resources/${panel.id}/permissions`, {
      login: target, can_read: flags.read, can_update: flags.update, can_delete: flags.delete,
    });
    const what = Object.entries(flags).filter(([, v]) => v).map(([k]) => k).join(", ") || "—";
    note(r.status, `grant #${panel.id} → ${target}`, r.ok ? `✅ ${r.data.message}` : `⛔ ${errorText(r)}`);
    if (r.ok) loadPerms(panel.id);
    void what;
  }

  async function revoke(login: string) {
    if (!panel) return;
    const r = await api("DELETE", `/resources/${panel.id}/permissions/${login}`);
    note(r.status, `revoke #${panel.id} → ${login}`, r.ok ? "✅ права отозваны" : `⛔ ${errorText(r)}`);
    if (r.ok) loadPerms(panel.id);
  }

  return (
    <div className="layout">
      <div className="card">
        <h2>Ресурсы</h2>
        <p className="muted">Кнопки доступны всем — решение о доступе принимает backend. Результат каждой попытки виден в журнале справа.</p>
        <button className="ghost" onClick={load}>Обновить</button>
        <table>
          <thead><tr><th>#</th><th>Название</th><th>Владелец</th><th>Мои права</th><th>Действия</th></tr></thead>
          <tbody>
            {items.map((it) => (
              <tr key={it.id}>
                <td>{it.id}</td><td>{it.title}</td><td>{it.owner}</td><td>{rightsBadge(it.rights)}</td>
                <td className="actions">
                  <button className="primary" onClick={() => read(it)}>Читать</button>
                  <button className="primary" onClick={() => edit(it)}>Изменить</button>
                  <button className="danger" onClick={() => remove(it)}>Удалить</button>
                  <button className="ghost" onClick={() => openPanel(it)}>Права</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>

        <h3>Создать ресурс (вы станете владельцем)</h3>
        <form onSubmit={create} className="create">
          <input placeholder="Название" value={title} onChange={(e) => setTitle(e.target.value)} required />
          <textarea placeholder="Содержимое" value={content} onChange={(e) => setContent(e.target.value)} />
          <button type="submit" className="primary">Создать</button>
        </form>

        {panel && (
          <div className="perm-panel">
            <h3>Права на ресурс #{panel.id} «{panel.title}»</h3>
            <table>
              <thead><tr><th>Пользователь</th><th>read</th><th>update</th><th>delete</th><th /></tr></thead>
              <tbody>
                {perms.map((p) => (
                  <tr key={p.login}>
                    <td>{p.login}</td>
                    <td>{p.read ? "✔" : "—"}</td><td>{p.update ? "✔" : "—"}</td><td>{p.delete ? "✔" : "—"}</td>
                    <td><a href="#" onClick={(e) => { e.preventDefault(); revoke(p.login); }}>отозвать</a></td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="grant">
              <select value={target} onChange={(e) => setTarget(e.target.value)}>
                {users.map((u) => <option key={u}>{u}</option>)}
              </select>
              {(["read", "update", "delete"] as const).map((k) => (
                <label key={k}><input type="checkbox" checked={flags[k]} onChange={(e) => setFlags({ ...flags, [k]: e.target.checked })} /> {k}</label>
              ))}
              <button className="primary" onClick={grant}>Выдать / изменить</button>
              <button className="ghost" onClick={() => setPanel(null)}>Закрыть</button>
            </div>
          </div>
        )}
      </div>

      <aside className="card">
        <h2>Журнал проверок доступа</h2>
        <button className="ghost small" onClick={() => setJournal([])}>Очистить</button>
        {journal.map((j, i) => (
          <div key={i} className={`entry ${j.status < 400 ? "good" : "bad"}`}>
            <span className="muted">{j.time}</span> <code><b>{j.status}</b> {j.who}</code> · {j.action}
            <div>{j.text}</div>
          </div>
        ))}
      </aside>
    </div>
  );
}
