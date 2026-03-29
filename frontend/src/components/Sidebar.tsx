// frontend/src/components/Sidebar.tsx
import { NavLink } from "react-router-dom";
import { Upload, List, Play, BarChart2, Bug, Settings } from "lucide-react";
import { cn } from "@/lib/utils";

const links = [
  { to: "/upload", icon: Upload, label: "Upload" },
  { to: "/testcases", icon: List, label: "Test Cases" },
  { to: "/run", icon: Play, label: "Run" },
  { to: "/results", icon: BarChart2, label: "Results" },
  { to: "/report", icon: Bug, label: "Report" },
  { to: "/settings", icon: Settings, label: "Settings" },
];

export function Sidebar() {
  return (
    <aside className="w-40 h-screen bg-gray-900 text-white flex flex-col pt-4 shrink-0">
      <div className="px-4 py-2 text-lg font-bold text-white mb-4">AIAuto</div>
      {links.map(({ to, icon: Icon, label }) => (
        <NavLink key={to} to={to}
          className={({ isActive }) =>
            cn("flex items-center gap-2 px-4 py-2 text-sm hover:bg-gray-700",
               isActive && "bg-gray-700 font-semibold")}>
          <Icon size={16} /> {label}
        </NavLink>
      ))}
    </aside>
  );
}
