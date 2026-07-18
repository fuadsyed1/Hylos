import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { API_BASE_URL } from "../api";

export default function AuthPage() {
  const navigate = useNavigate();
  const [mode, setMode] = useState("login");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const handleSubmit = async () => {
    const endpoint = mode === "login" ? "/login" : "/signup";

    const body =
      mode === "login"
        ? { username, password }
        : { username, email, password };

      const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });

    const data = await response.json();

    if (!data.success) {
      alert(data.error || "Authentication failed");
      return;
    }

    const user = mode === "login" ? data.user : {
      id: data.user_id,
      username: data.username,
      email: data.email,
    };

    localStorage.setItem("user_id", user.id);
    localStorage.setItem("username", user.username);

    navigate("/workspace");
  };

  return (
    <div className="auth-page">
      <div className="auth-card">
        <h1>{mode === "login" ? "Login" : "Sign Up"}</h1>

        <input
          value={username}
          onChange={(event) => setUsername(event.target.value)}
          placeholder="Username"
        />

        {mode === "signup" && (
          <input
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            placeholder="Email"
          />
        )}

        <input
          type="password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          placeholder="Password"
        />

        <button onClick={handleSubmit}>
          {mode === "login" ? "Login" : "Create Account"}
        </button>

        <p onClick={() => setMode(mode === "login" ? "signup" : "login")}>
          {mode === "login"
            ? "Need an account? Sign up"
            : "Already have an account? Login"}
        </p>
      </div>
    </div>
  );
}
