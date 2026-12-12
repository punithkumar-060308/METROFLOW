import { BrowserRouter, Routes, Route } from "react-router-dom";
import AppLayout from "./layouts/AppLayout";
import AdminGuard from "./components/common/AdminGuard";
import Home from "./pages/Home";
import PassengerDashboard from "./pages/PassengerDashboard";
import RoutePlanner from "./pages/RoutePlanner";
import Stations from "./pages/Stations";
import AdminLogin from "./pages/AdminLogin";
import AdminDashboard from "./pages/AdminDashboard";
import DemandAnalytics from "./pages/DemandAnalytics";
import Predictions from "./pages/Predictions";
import Congestion from "./pages/Congestion";
import Optimization from "./pages/Optimization";
import Reports from "./pages/Reports";
import OperationsSimulator from "./pages/OperationsSimulator";
import ScenarioLab from "./pages/ScenarioLab";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppLayout />}>
          <Route path="/" element={<Home />} />
          <Route path="/passenger" element={<PassengerDashboard />} />
          <Route path="/route-planner" element={<RoutePlanner />} />
          <Route path="/stations" element={<Stations />} />
          <Route path="/admin/login" element={<AdminLogin />} />

          <Route element={<AdminGuard />}>
            <Route path="/admin" element={<AdminDashboard />} />
            <Route path="/analytics" element={<DemandAnalytics />} />
            <Route path="/predictions" element={<Predictions />} />
            <Route path="/congestion" element={<Congestion />} />
            <Route path="/optimization" element={<Optimization />} />
            <Route path="/reports" element={<Reports />} />
            <Route path="/simulator" element={<OperationsSimulator />} />
            <Route path="/scenarios" element={<ScenarioLab />} />
          </Route>
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
