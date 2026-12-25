import React from "react";
import { NavLink, useNavigate } from "react-router-dom";
import {
  LayoutDashboard,
  UploadCloud,
  FileText,
  History,
  Bell,
  User,
  LogOut,
  ShieldCheck,
  AlertTriangle,
  Sliders,
  BarChart3,
  Settings,
  Clock,
  Users,
  Sparkles,
} from "lucide-react";
import { useAuth } from "../../context/AuthContext";

const EMPLOYEE_NAV = [
  { to: "/employee/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/employee/claims/new", label: "New Expense Claim", icon: UploadCloud },
  { to: "/employee/claims", label: "My Claims", icon: FileText },
  { to: "/employee/history", label: "Claim History", icon: History },
  { to: "/employee/notifications", label: "Notifications", icon: Bell },
  { to: "/employee/profile", label: "My Profile", icon: User },
];

const FINANCE_NAV = [
  { to: "/finance/dashboard", label: "Finance Dashboard", icon: LayoutDashboard },
  { to: "/finance/pending", label: "Pending Claims", icon: Clock },
  { to: "/finance/claims", label: "All Claims", icon: FileText },
  { to: "/finance/audit", label: "Policy Audits", icon: ShieldCheck },
  { to: "/finance/duplicates", label: "Duplicate Alerts", icon: AlertTriangle },
  { to: "/finance/policies", label: "Policies", icon: Sliders },
  { to: "/finance/reports", label: "Reports", icon: BarChart3 },
  { to: "/finance/notifications", label: "Notifications", icon: Bell },
  { to: "/finance/settings", label: "Settings", icon: Settings },
  { to: "/finance/profile", label: "My Profile", icon: User },
];

const MANAGER_NAV = [
  { to: "/manager/dashboard", label: "Manager Dashboard", icon: LayoutDashboard },
  { to: "/manager/claims", label: "Team Claims", icon: Users },
  { to: "/manager/notifications", label: "Notifications", icon: Bell },
  { to: "/manager/profile", label: "My Profile", icon: User },
];

export { EMPLOYEE_NAV, MANAGER_NAV, FINANCE_NAV };

export default function Sidebar() {
  const { user, isFinance, isManager, logout } = useAuth();
  const navigate = useNavigate();
  const items = isFinance ? FINANCE_NAV : isManager ? MANAGER_NAV : EMPLOYEE_NAV;

  const handleLogout = async () => {
    await logout();
    navigate("/", { replace: true });
  };

  return (
    <aside className="hidden lg:flex lg:w-64 lg:flex-col lg:fixed lg:inset-y-0 bg-white border-r border-[#E9EAF1]">
      <div className="flex items-center gap-3 px-6 py-5 border-b border-[#E9EAF1]">
        <div className="h-10 w-10 rounded-xl bg-[#7776C7] text-white flex items-center justify-center shadow-sm">
          <Sparkles className="h-5 w-5" />
        </div>
        <div className="min-w-0">
          <p className="text-sm font-bold text-[#273044] truncate">IntelliClaim AI</p>
          <p className="text-[11px] text-[#788195] truncate">
            {isFinance ? "Finance Executive" : isManager ? "Manager Portal" : "Employee Portal"}
          </p>
        </div>
      </div>

      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {items.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to.endsWith("/dashboard")}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition ${
                isActive
                  ? "bg-[#F0EDFF] text-[#7776C7]"
                  : "text-[#788195] hover:bg-[#F8FAFC] hover:text-[#273044]"
              }`
            }
          >
            <Icon className="h-4 w-4 shrink-0" />
            <span className="truncate">{label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="p-4 border-t border-[#E9EAF1] space-y-3">
        <div className="rounded-xl bg-[#F8FAFC] p-3 border border-[#E9EAF1]">
          <p className="text-xs font-semibold text-[#273044] truncate">{user?.full_name || "User"}</p>
          <p className="text-[11px] text-[#788195] truncate">
            {user?.employee_id ? `${user.employee_id} · ` : ""}{user?.department || "Meridian Services"}
          </p>
        </div>
        <button
          onClick={handleLogout}
          className="w-full flex items-center justify-center gap-2 px-3.5 py-2 rounded-xl border border-[#E9EAF1] text-sm font-medium text-[#788195] hover:text-red-600 hover:border-red-200 hover:bg-red-50 transition"
        >
          <LogOut className="h-4 w-4" />
          Logout
        </button>
      </div>
    </aside>
  );
}
