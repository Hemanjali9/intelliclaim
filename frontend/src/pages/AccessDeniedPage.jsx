import React from "react";
import { Link } from "react-router-dom";
import { ShieldAlert, ArrowLeft } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export default function AccessDeniedPage() {
  const { homePath, user } = useAuth();

  return (
    <div className="min-h-[70vh] flex items-center justify-center px-4">
      <div className="bg-white rounded-2xl border border-[#E9EAF1] shadow-sm p-8 max-w-md w-full text-center">
        <div className="h-14 w-14 rounded-2xl bg-red-50 text-red-600 flex items-center justify-center mx-auto mb-4">
          <ShieldAlert className="h-7 w-7" />
        </div>
        <h1 className="text-xl font-bold text-[#273044]">Access Denied</h1>
        <p className="text-sm text-[#788195] mt-2">
          Your account ({user?.role || "Unknown"}) does not have permission to view this page.
        </p>
        <Link
          to={homePath}
          className="inline-flex items-center gap-2 mt-6 px-4 py-2.5 rounded-xl bg-[#7776C7] text-white text-sm font-medium hover:bg-[#6665b8] transition"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Dashboard
        </Link>
      </div>
    </div>
  );
}
