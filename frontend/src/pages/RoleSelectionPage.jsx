import React from "react";
import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { Briefcase, Users, ShieldCheck, ArrowRight, Sparkles } from "lucide-react";

export default function RoleSelectionPage() {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-[#F8FAFC] flex flex-col items-center justify-center px-4 py-10">
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.25 }}
        className="w-full max-w-5xl"
      >
        <div className="text-center mb-10">
          <div className="h-14 w-14 rounded-2xl bg-[#7776C7] text-white flex items-center justify-center mx-auto mb-4 shadow-sm">
            <Sparkles className="h-7 w-7" />
          </div>
          <h1 className="text-2xl sm:text-4xl font-bold text-[#273044] tracking-tight">
            Welcome to IntelliClaim AI
          </h1>
          <p className="text-sm sm:text-base text-[#788195] mt-2 max-w-xl mx-auto">
            Choose how you want to access the platform.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {/* Card 1: Employee Portal */}
          <div className="bg-white rounded-3xl border border-[#E9EAF1] p-7 shadow-sm hover:border-[#7776C7]/50 hover:shadow-md transition flex flex-col">
            <div className="h-12 w-12 rounded-2xl bg-[#F0EDFF] text-[#7776C7] flex items-center justify-center mb-5">
              <Briefcase className="h-6 w-6" />
            </div>
            <h2 className="text-lg font-bold text-[#273044]">Employee Portal</h2>
            <p className="text-sm text-[#788195] mt-2 leading-relaxed flex-1">
              Submit and track your business expenses with automatic receipt OCR and AI extraction.
            </p>
            <button
              onClick={() => navigate("/employee/auth")}
              className="mt-6 w-full py-3 px-4 rounded-xl bg-[#7776C7] hover:bg-[#6665b8] text-white text-sm font-semibold inline-flex items-center justify-center gap-2 transition min-h-[48px]"
            >
              Continue as Employee
              <ArrowRight className="h-4 w-4" />
            </button>
          </div>

          {/* Card 2: Manager Portal */}
          <div className="bg-white rounded-3xl border border-[#E9EAF1] p-7 shadow-sm hover:border-amber-500/50 hover:shadow-md transition flex flex-col">
            <div className="h-12 w-12 rounded-2xl bg-amber-50 text-amber-600 flex items-center justify-center mb-5">
              <Users className="h-6 w-6" />
            </div>
            <h2 className="text-lg font-bold text-[#273044]">Manager Portal</h2>
            <p className="text-sm text-[#788195] mt-2 leading-relaxed flex-1">
              Review your team&apos;s expense claims, inspect receipts &amp; policy findings, and approve or request info.
            </p>
            <button
              onClick={() => navigate("/manager/auth")}
              className="mt-6 w-full py-3 px-4 rounded-xl bg-amber-600 hover:bg-amber-700 text-white text-sm font-semibold inline-flex items-center justify-center gap-2 transition min-h-[48px]"
            >
              Continue as Manager
              <ArrowRight className="h-4 w-4" />
            </button>
          </div>

          {/* Card 3: Finance Executive Portal */}
          <div className="bg-white rounded-3xl border border-[#E9EAF1] p-7 shadow-sm hover:border-emerald-500/50 hover:shadow-md transition flex flex-col">
            <div className="h-12 w-12 rounded-2xl bg-emerald-50 text-emerald-600 flex items-center justify-center mb-5">
              <ShieldCheck className="h-6 w-6" />
            </div>
            <h2 className="text-lg font-bold text-[#273044]">Finance Executive</h2>
            <p className="text-sm text-[#788195] mt-2 leading-relaxed flex-1">
              Audit company-wide claims, manage policies, complete final approvals, and export monthly reports.
            </p>
            <button
              onClick={() => navigate("/finance/auth")}
              className="mt-6 w-full py-3 px-4 rounded-xl bg-[#273044] hover:bg-[#1e2636] text-white text-sm font-semibold inline-flex items-center justify-center gap-2 transition min-h-[48px]"
            >
              Continue as Finance
              <ArrowRight className="h-4 w-4" />
            </button>
          </div>
        </div>

        <p className="text-center text-xs text-[#788195] mt-8">
          Meridian Services Pvt Ltd • Employee → Manager → Finance Executive 3-Stage Approval Workflow
        </p>
      </motion.div>
    </div>
  );
}
