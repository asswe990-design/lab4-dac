import { Link, Navigate, Route, Routes, useNavigate } from "react-router-dom";
import { clearSession, getLogin, getToken } from "./api";
import Login from "./pages/Login";
import Register from "./pages/Register";
import Resources from "./pages/Resources";

export default function App() {
  const navigate = useNavigate();
  const login = getLogin();
  return (
    <>
      <header className="bar">
        <strong>Lab 4 · Дискреционная модель доступа (DAC)</strong>
        <nav>
          {getToken() ? (
            <>
              <span>Пользователь: <b>{login}</b></span>
              <Link to="/resources">Ресурсы</Link>
              <a href="#" onClick={(e) => { e.preventDefault(); clearSession(); navigate("/login"); }}>Выйти</a>
            </>
          ) : (
            <>
              <Link to="/register">Регистрация</Link>
              <Link to="/login">Вход</Link>
            </>
          )}
        </nav>
      </header>
      <main>
        <Routes>
          <Route path="/register" element={<Register />} />
          <Route path="/login" element={<Login />} />
          <Route path="/resources" element={getToken() ? <Resources /> : <Navigate to="/login" />} />
          <Route path="*" element={<Navigate to={getToken() ? "/resources" : "/register"} />} />
        </Routes>
      </main>
    </>
  );
}
