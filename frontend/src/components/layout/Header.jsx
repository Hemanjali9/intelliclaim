import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Bell, Globe, LogOut, Menu, Sparkles } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { useLanguage } from "../../context/LanguageContext";
import { notificationService } from "../../services/authService";

export default function Header({ onOpenDrawer }) {
  const { lang, setLang } = useLanguage();
  const { user, isFinance, isManager, logout } = useAuth();
  const navigate = useNavigate();
  const [unread, setUnread] = useState(0);

  useEffect(() => {
    let active = true;
    const fetchCount = () => {
      notificationService
        .unreadCount()
        .then((res) => {
          if (active) setUnread(res.unread_count || 0);
        })
        .catch(() => {});
    };
    fetchCount();
    const timer = setInterval(fetchCount, 30000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [user?.id]);

  const initials = (user?.full_name || "U")
    .split(" ")
    .map((p) => p[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  const notifPath = isFinance
    ? "/finance/notifications"
    : isManager
    ? "/manager/notifications"
    : "/employee/notifications";
  const profilePath = isFinance
    ? "/finance/profile"
    : isManager
    ? "/manager/profile"
    : "/employee/profile";

  const handleLogout = async () => {
    await logout();
    navigate("/", { replace: true });
  };

  return (
    <header className="sticky top-0 z-30 bg-white/90 backdrop-blur-md border-b border-[#E9EAF1]">
      <div className="flex items-center justify-between px-4 sm:px-6 h-16">
        <div className="flex items-center gap-3 lg:hidden">
          <button
            onClick={onOpenDrawer}
            className="p-2 rounded-xl border border-[#E9EAF1] text-[#273044] hover:bg-[#F8FAFC]"
            aria-label="Open menu"
          >
            <Menu className="h-5 w-5" />
          </button>
          <div className="flex items-center gap-2">
            <div className="h-8 w-8 rounded-lg bg-[#7776C7] text-white flex items-center justify-center">
              <Sparkles className="h-4 w-4" />
            </div>
            <span className="font-bold text-sm text-[#273044] truncate max-w-[160px] sm:max-w-none">
              IntelliClaim AI
            </span>
          </div>
        </div>

        <div className="hidden lg:block">
          <p className="text-xs text-[#788195] font-medium">
            Meridian Services Pvt Ltd •{" "}
            <span className="text-[#7776C7] font-semibold">
              {isFinance ? "Finance Executive Workspace" : isManager ? "Manager Review Workspace" : "Employee Expense Workspace"}
            </span>
          </p>
        </div>

        <div className="flex items-center gap-2 sm:gap-3">
          <div className="hidden sm:flex items-center gap-1.5 rounded-xl border border-[#E9EAF1] bg-[#F8FAFC] px-2.5 py-1.5">
            <Globe className="h-4 w-4 text-[#7776C7]" />
            <select
              value={lang}
              onChange={(e) => setLang(e.target.value)}
              aria-label="Interface language"
              className="bg-transparent text-xs sm:text-sm font-medium text-[#273044] focus:outline-none cursor-pointer"
            >
              <option value="en">English</option>
              <option value="te">తెలుగు</option>
              <option value="hi">हिन्दी</option>
            </select>
          </div>

          <Link
            to={notifPath}
            className="relative p-2 rounded-xl border border-[#E9EAF1] bg-[#F8FAFC] text-[#788195] hover:text-[#7776C7] transition"
            aria-label="Notifications"
          >
            <Bell className="h-4 w-4" />
            {unread > 0 && (
              <span className="absolute -top-1 -right-1 h-4 min-w-[16px] px-1 rounded-full bg-red-500 text-white text-[10px] font-bold flex items-center justify-center">
                {unread > 99 ? "99+" : unread}
              </span>
            )}
          </Link>

          <Link
            to={profilePath}
            className="hidden sm:flex items-center gap-2 pl-2 border-l border-[#E9EAF1] hover:opacity-80 transition"
          >
            <div className="h-8 w-8 rounded-full bg-[#F0EDFF] text-[#7776C7] font-semibold text-xs flex items-center justify-center">
              {initials}
            </div>
            <div className="text-xs leading-tight">
              <p className="font-semibold text-[#273044]">{user?.full_name || "User"}</p>
              <p className="text-[#788195]">{isFinance ? "Finance Exec" : isManager ? "Manager" : "Employee"}</p>
            </div>
          </Link>

          <button
            onClick={handleLogout}
            className="lg:hidden p-2 rounded-xl border border-[#E9EAF1] text-[#788195] hover:text-red-600 hover:bg-red-50 transition"
            aria-label="Logout"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </div>
    </header>
  );
}
