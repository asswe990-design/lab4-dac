// Токен хранится в sessionStorage: в разных вкладках можно работать под разными пользователями.
export type ApiResult<T = any> = { status: number; ok: boolean; data: T };

export const getToken = () => sessionStorage.getItem("token");
export const getLogin = () => sessionStorage.getItem("login");

export function setSession(token: string, login: string) {
  sessionStorage.setItem("token", token);
  sessionStorage.setItem("login", login);
}

export function clearSession() {
  sessionStorage.removeItem("token");
  sessionStorage.removeItem("login");
}

export async function api<T = any>(method: string, path: string, body?: unknown): Promise<ApiResult<T>> {
  const headers: Record<string, string> = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const token = getToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;
  const res = await fetch(`/api${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  let data: any = null;
  try {
    data = await res.json();
  } catch {
    /* пустой ответ */
  }
  return { status: res.status, ok: res.ok, data };
}

export const errorText = (r: ApiResult) =>
  typeof r.data?.detail === "string" ? r.data.detail : r.ok ? "ok" : "ошибка запроса";
