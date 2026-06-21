import { Navigate, Route, Routes } from "react-router-dom";
import { AppLayout } from "./components/AppLayout";
import Accounts from "./routes/Accounts";
import Dashboard from "./routes/Dashboard";
import Posts from "./routes/Posts";
import Reports from "./routes/Reports";
import Settings from "./routes/Settings";
import System from "./routes/System";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/dashboard" replace />} />
      <Route path="/dashboard" element={<AppLayout><Dashboard /></AppLayout>} />
      <Route path="/accounts" element={<AppLayout><Accounts /></AppLayout>} />
      <Route path="/settings" element={<AppLayout><Settings /></AppLayout>} />
      <Route path="/posts" element={<AppLayout><Posts /></AppLayout>} />
      <Route path="/reports" element={<AppLayout><Reports /></AppLayout>} />
      <Route path="/system" element={<AppLayout><System /></AppLayout>} />
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  );
}
