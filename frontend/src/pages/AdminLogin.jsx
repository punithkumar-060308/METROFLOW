import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { loginUser, registerUser } from "../services/api";

export default function AdminLogin() {
  const navigate = useNavigate();
  const [mode, setMode] = useState("login");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const data =
        mode === "login"
          ? await loginUser(username, password)
          : await registerUser({ username, email, password, role: "admin" });

      if (data.user?.role !== "admin") {
        setError("This portal requires an administrator account.");
        setLoading(false);
        return;
      }

      localStorage.setItem("metroflow_token", data.access_token);
      localStorage.setItem("metroflow_user", JSON.stringify(data.user));
      navigate("/admin");
    } catch (err) {
      setError(err?.response?.data?.detail || err?.message || "Authentication failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex-1 flex items-center justify-center py-8">
      <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-6 sm:p-8 shadow-sm space-y-5">
        <div>
          <h1 className="text-xl font-bold text-slate-900">
            {mode === "login" ? "Operations Portal Sign In" : "Create Operations Account"}
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            Sign in with your administrator credentials to access analytics, simulator, ML forecasting, and optimization tools.
          </p>
        </div>

        <div className="flex rounded-lg bg-slate-100 p-1 border border-slate-200 text-xs font-medium">
          <button
            type="button"
            onClick={() => {
              setMode("login");
              setError(null);
            }}
            className={`flex-1 py-1.5 rounded-md transition cursor-pointer ${
              mode === "login" ? "bg-white text-sky-700 shadow-xs font-semibold" : "text-slate-600 hover:text-slate-900"
            }`}
          >
            Sign In
          </button>
          <button
            type="button"
            onClick={() => {
              setMode("register");
              setError(null);
            }}
            className={`flex-1 py-1.5 rounded-md transition cursor-pointer ${
              mode === "register" ? "bg-white text-sky-700 shadow-xs font-semibold" : "text-slate-600 hover:text-slate-900"
            }`}
          >
            Register Admin
          </button>
        </div>

        {error && (
          <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-700">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Username</label>
            <input
              type="text"
              required
              minLength={3}
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="admin_user"
              className="w-full rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 text-sm text-slate-900 focus:outline-none focus:border-sky-600"
            />
          </div>

          {mode === "register" && (
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="admin@metroflow.local"
                className="w-full rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 text-sm text-slate-900 focus:outline-none focus:border-sky-600"
              />
            </div>
          )}

          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Password</label>
            <input
              type="password"
              required
              minLength={6}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="w-full rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 text-sm text-slate-900 focus:outline-none focus:border-sky-600"
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-lg bg-sky-600 hover:bg-sky-700 disabled:opacity-50 text-white font-semibold py-2.5 text-sm transition cursor-pointer"
          >
            {loading
              ? "Authenticating..."
              : mode === "login"
              ? "Sign In"
              : "Create Admin Account"}
          </button>
        </form>
      </div>
    </div>
  );
}
