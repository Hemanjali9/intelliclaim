import React from "react";
import { NavLink, useNavigate } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import { LogOut, X } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { EMPLOYEE_NAV, MANAGER_NAV, FINANCE_NAV } from "./Sidebar";

export default function MobileNavigation({ drawerOpen, onCloseDrawer }) {
  const { isFinance, isManager, logout } = useAuth();
  const navigate = useNavigate();
  const items = isFinance ? FINANCE_NAV : isManager ? MANAGER_NAV : EMPLOYEE_NAV;

  const handleLogout = async () => {
    onCloseDrawer();
    await logout();
    navigate("/", { replace: true });
  };

  return (
    <>
      <AnimatePresence>
        {drawerOpen && (
          <div className="fixed inset-0 z-50 lg:hidden">
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={onCloseDrawer}
              className="fixed inset-0 bg-[#273044]/30"
            />
            <motion.div
              initial={{ x: "-100%" }}
              animate={{ x: 0 }}
              exit={{ x: "-100%" }}
              transition={{ type: "spring", damping: 28, stiffness: 280 }}
              className="relative z-10 w-72 max-w-[85vw] h-full bg-white border-r border-[#E9EAF1] p-4 flex flex-col"
            >
              <div className="flex items-center justify-between pb-4 border-b border-[#E9EAF1]">
                <span className="font-bold text-[#273044]">IntelliClaim AI</span>
                <button onClick={onCloseDrawer} className="p-1.5 rounded-lg text-[#788195]">
                  <X className="h-5 w-5" />
                </button>
              </div>
              <nav className="mt-4 space-y-1 flex-1 overflow-y-auto">
                {items.map(({ to, label, icon: Icon }) => (
                  <NavLink
                    key={to}
                    to={to}
                    end={to.endsWith("/dashboard")}
                    onClick={onCloseDrawer}
                    className={({ isActive }) =>
                      `flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium ${
                        isActive ? "bg-[#F0EDFF] text-[#7776C7]" : "text-[#788195]"
                      }`
                    }
                  >
                    <Icon className="h-4 w-4" />
                    <span>{label}</span>
                  </NavLink>
                ))}
              </nav>
              <button
                onClick={handleLogout}
                className="mt-4 w-full flex items-center justify-center gap-2 px-3.5 py-2.5 rounded-xl border border-[#E9EAF1] text-sm font-medium text-red-600 hover:bg-red-50"
              >
                <LogOut className="h-4 w-4" />
                Logout
              </button>
            </motion.div>
          </div>
        )}
      </AnimatePresence>

      <nav className="lg:hidden fixed bottom-0 inset-x-0 z-30 bg-white/95 backdrop-blur-md border-t border-[#E9EAF1] px-2 pt-1.5 safe-bottom flex items-center justify-around">
        {items.slice(0, 5).map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to.endsWith("/dashboard")}
            className={({ isActive }) =>
              `flex flex-col items-center gap-0.5 px-2 py-1 rounded-xl text-[11px] font-medium ${
                isActive ? "text-[#7776C7]" : "text-[#788195]"
              }`
            }
          >
            <Icon className="h-4 w-4" />
            <span className="truncate max-w-[60px]">{label.split(" ")[0]}</span>
          </NavLink>
        ))}
      </nav>
    </>
  );
}
