import { NavLink, Navigate, Outlet, useNavigate } from "react-router-dom";

const adminLinks = [
  { to: "/admin", label: "Admin KPIs" },
  { to: "/simulator", label: "Operations Simulator" },
  { to: "/scenarios", label: "Scenario Lab" },
  { to: "/analytics", label: "Demand Analytics" },
  { to: "/predictions", label: "ML Predictions" },
  { to: "/congestion", label: "Congestion" },
  { to: "/optimization", label: "Optimization" },
  { to: "/reports", label: "Reports" },
];

export default function AdminGuard() {
  const navigate = useNavigate();
  const token = localStorage.getItem("metroflow_token");
  const rawUser = localStorage.getItem("metroflow_user");
  let user = null;
  try {
    user = rawUser ? JSON.parse(rawUser) : null;
  } catch {
    user = null;
  }

  if (!token || user?.role !== "admin") {
    return <Navigate to="/admin/login" replace />;
  }

  function handleLogout() {
    localStorage.removeItem("metroflow_token");
    localStorage.removeItem("metroflow_user");
    navigate("/admin/login");
  }

  return (
    <div className="space-y-5">
      <div className="rounded-xl border border-slate-200 bg-white px-4 py-2.5 shadow-xs flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-1.5 text-xs font-medium">
          {adminLinks.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `px-3 py-1.5 rounded-md transition ${
                  isActive
                    ? "bg-sky-50 text-sky-700 border border-sky-200 font-semibold"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </div>
        <div className="flex items-center gap-3 text-xs">
          <span className="text-slate-500">
            Signed in as <strong className="text-slate-900">{user.username}</strong>
          </span>
          <button
            type="button"
            onClick={handleLogout}
            className="px-2.5 py-1 rounded bg-slate-100 hover:bg-slate-200 text-slate-700 transition cursor-pointer"
          >
            Sign Out
          </button>
        </div>
      </div>

      <Outlet />
    </div>
  );
}
