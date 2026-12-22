import React, { useState } from "react";
import { motion } from "framer-motion";
import Sidebar from "./Sidebar";
import Header from "./Header";
import MobileNavigation from "./MobileNavigation";

export default function AppLayout({ children }) {
  const [drawerOpen, setDrawerOpen] = useState(false);

  return (
    <div className="min-h-screen bg-[#F8FAFC] text-[#273044]">
      <Sidebar />
      <div className="lg:pl-64 flex flex-col min-h-screen">
        <Header onOpenDrawer={() => setDrawerOpen(true)} />
        <main className="flex-1 px-4 sm:px-6 lg:px-8 py-6 pb-24 lg:pb-8 max-w-7xl w-full mx-auto">
          <motion.div
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.2 }}
          >
            {children}
          </motion.div>
        </main>
      </div>
      <MobileNavigation drawerOpen={drawerOpen} onCloseDrawer={() => setDrawerOpen(false)} />
    </div>
  );
}
