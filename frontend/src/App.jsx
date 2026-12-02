import { useEffect, useState } from "react";
import { clearToken, getToken, saveToken, setOnUnauthorized } from "./api.js";
import Login from "./pages/Login.jsx";
import Register from "./pages/Register.jsx";
import Dashboard from "./pages/Dashboard.jsx";

// A tiny "router": we just remember which screen to show.
export default function App() {
  const [screen, setScreen] = useState(getToken() ? "dashboard" : "login");
  const [name, setName] = useState(localStorage.getItem("name") || "");
  const [notice, setNotice] = useState(""); // e.g. "Account created" shown on Login

  useEffect(() => {
    // Any 401 from the API (expired or bad token) -> back to Login
    setOnUnauthorized(() => setScreen("login"));
  }, []);

  function handleLogin(token, userName) {
    saveToken(token);
    localStorage.setItem("name", userName);
    setName(userName);
    setScreen("dashboard");
  }

  function handleLogout() {
    clearToken();
    localStorage.removeItem("name");
    setScreen("login");
  }

  if (screen === "dashboard") {
    return <Dashboard name={name} onLogout={handleLogout} />;
  }
  if (screen === "register") {
    return (
      <Register
        onDone={() => { setNotice("Account created. Please log in."); setScreen("login"); }}
        onShowLogin={() => setScreen("login")}
      />
    );
  }
  return (
    <Login
      notice={notice}
      onLogin={(token, userName) => { setNotice(""); handleLogin(token, userName); }}
      onShowRegister={() => { setNotice(""); setScreen("register"); }}
    />
  );
}
