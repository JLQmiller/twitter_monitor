import { BarChart3, FileText, Newspaper, Settings, SlidersHorizontal, Users } from "lucide-react";
import { NavLink } from "react-router-dom";

const nav = [
  { to: "/dashboard", label: "Dashboard", icon: BarChart3 },
  { to: "/accounts", label: "Monitored", icon: Users },
  { to: "/settings", label: "Settings", icon: SlidersHorizontal },
  { to: "/posts", label: "Posts", icon: Newspaper },
  { to: "/reports", label: "Reports", icon: FileText },
  { to: "/system", label: "System", icon: Settings }
];

export function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">X Monitor</div>
        <nav className="nav" aria-label="Primary">
          {nav.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink key={item.to} to={item.to} className={({ isActive }) => `nav-link${isActive ? " active" : ""}`}>
                <Icon size={18} aria-hidden="true" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>
      </aside>
      <main className="main">{children}</main>
    </div>
  );
}
