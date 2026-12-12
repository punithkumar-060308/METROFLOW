import { Link, NavLink, Outlet } from "react-router-dom";

const passengerLinks = [
  { to: "/", label: "Overview" },
  { to: "/passenger", label: "Passenger Hub" },
  { to: "/route-planner", label: "Route Planner" },
  { to: "/stations", label: "Stations" },
];

export default function AppLayout() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 flex flex-col">
      <header className="border-b border-slate-200 bg-white/95 backdrop-blur sticky top-0 z-30 shadow-xs">
        <div className="w-full px-4 sm:px-6 lg:px-8 py-3 flex flex-wrap items-center justify-between gap-4">
          <Link to="/" className="flex items-center gap-3">
            <div className="h-9 w-9 rounded-lg bg-emerald-600 flex items-center justify-center text-white font-bold text-sm shadow-xs">
              MF
            </div>
            <div>
              <span className="text-lg font-bold tracking-tight text-slate-900 block leading-tight">
                METROFLOW
              </span>
              <span className="text-[11px] text-slate-500 block">
                Bengaluru Namma Metro Optimization Prototype
              </span>
            </div>
          </Link>

          <nav className="flex flex-wrap items-center gap-1.5 text-xs font-medium">
            {passengerLinks.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
                className={({ isActive }) =>
                  `px-3 py-1.5 rounded-md transition ${
                    isActive
                      ? "bg-emerald-50 text-emerald-700 border border-emerald-200 font-semibold"
                      : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
        </div>
      </header>

      <main className="flex-1 w-full px-4 sm:px-6 lg:px-8 py-5 flex flex-col">
        <Outlet />
      </main>

      <footer className="border-t border-slate-200 bg-white px-4 sm:px-6 lg:px-8 py-4 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
        <span>
          METROFLOW Decision-Support Prototype — Data sourced from BMRCL RTI &amp; Community GTFS (not official live telemetry).
        </span>
        <Link
          to="/admin/login"
          className="text-slate-600 hover:text-emerald-700 transition font-medium"
        >
          Admin Login
        </Link>
      </footer>
    </div>
  );
}
