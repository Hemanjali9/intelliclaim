import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Users,
  Clock,
  CheckCircle2,
  XCircle,
  AlertCircle,
  IndianRupee,
  ArrowRight,
  FileText,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { managerService } from "../services/authService";
import { useToast } from "../components/common/Toast";
import Skeleton from "../components/common/Skeleton";
import Badge from "../components/common/Badge";
import EmptyState from "../components/common/EmptyState";

const formatINR = (v) =>
  `₹${Number(v || 0).toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;

export default function ManagerDashboardPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    managerService
      .getDashboard()
      .then((res) => setData(res))
      .catch((err) => showToast(err.message, "error"))
      .finally(() => setLoading(false));
  }, [showToast]);

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-24" />
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          {[...Array(4)].map((_, i) => <Skeleton key={i} className="h-24" />)}
        </div>
        <Skeleton className="h-72" />
      </div>
    );
  }

  const s = data?.summary || {};
  const cards = [
    { label: "Pending My Review", value: s.pending_review || 0, icon: Clock, color: "text-amber-600 bg-amber-50" },
    { label: "Approved by Me", value: s.manager_approved || 0, icon: CheckCircle2, color: "text-emerald-600 bg-emerald-50" },
    { label: "Rejected by Me", value: s.manager_rejected || 0, icon: XCircle, color: "text-red-600 bg-red-50" },
    { label: "Pending Amount", value: formatINR(s.pending_amount), icon: IndianRupee, color: "text-[#7776C7] bg-[#F0EDFF]" },
    { label: "Team Members", value: s.team_size || 0, icon: Users, color: "text-blue-600 bg-blue-50" },
    { label: "Total Team Claims", value: s.total_team_claims || 0, icon: FileText, color: "text-slate-600 bg-slate-100" },
    { label: "Needs Info", value: s.needs_information || 0, icon: AlertCircle, color: "text-amber-600 bg-amber-50" },
    { label: "Total Team Claimed", value: formatINR(s.total_claimed_amount), icon: IndianRupee, color: "text-emerald-600 bg-emerald-50" },
  ];

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-2xl border border-[#E9EAF1] p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-[#273044]">
            Manager Dashboard — {user?.full_name}
          </h1>
          <p className="text-sm text-[#788195] mt-1">
            {user?.employee_id} • Review and approve your team&apos;s expense claims before final Finance approval.
          </p>
        </div>
        <Link
          to="/manager/claims"
          className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-amber-600 hover:bg-amber-700 text-white text-sm font-semibold transition shrink-0"
        >
          View All Team Claims <ArrowRight className="h-4 w-4" />
        </Link>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {cards.map(({ label, value, icon: Icon, color }) => (
          <div key={label} className="bg-white rounded-2xl border border-[#E9EAF1] p-4 flex items-center gap-3.5">
            <div className={`h-10 w-10 rounded-xl flex items-center justify-center shrink-0 ${color}`}>
              <Icon className="h-5 w-5" />
            </div>
            <div className="min-w-0">
              <p className="text-xs text-[#788195] truncate">{label}</p>
              <p className="text-lg font-bold text-[#273044] truncate">{value}</p>
            </div>
          </div>
        ))}
      </div>

      <div className="bg-white rounded-2xl border border-[#E9EAF1] p-6">
        <h2 className="text-base font-bold text-[#273044] mb-4">Pending Team Claims Queue</h2>
        {data?.pending_claims?.length ? (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs text-[#788195] border-b border-[#E9EAF1]">
                  <th className="pb-2.5 pr-4">Claim ID</th>
                  <th className="pb-2.5 pr-4">Employee</th>
                  <th className="pb-2.5 pr-4">Category</th>
                  <th className="pb-2.5 pr-4">Date</th>
                  <th className="pb-2.5 pr-4 text-right">Amount</th>
                  <th className="pb-2.5 pr-4">Policy Audit</th>
                  <th className="pb-2.5">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E9EAF1]">
                {data.pending_claims.map((c) => (
                  <tr key={c.id} className="hover:bg-[#F8FAFC]">
                    <td className="py-3 pr-4 font-semibold text-[#273044]">{c.claim_code}</td>
                    <td className="py-3 pr-4">
                      <p className="font-medium text-[#273044]">{c.employee_name}</p>
                      <p className="text-xs text-[#788195]">{c.employee_id}</p>
                    </td>
                    <td className="py-3 pr-4 text-[#788195]">{c.category}</td>
                    <td className="py-3 pr-4 text-[#788195]">{c.expense_date || c.submission_date}</td>
                    <td className="py-3 pr-4 text-right font-semibold text-[#273044]">{formatINR(c.claimed_amount)}</td>
                    <td className="py-3 pr-4"><Badge value={c.audit_status} /></td>
                    <td className="py-3">
                      <Link
                        to={`/manager/claims/${c.id}`}
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-[#F0EDFF] text-[#7776C7] text-xs font-semibold hover:bg-[#e5e0ff] transition"
                      >
                        Review <ArrowRight className="h-3.5 w-3.5" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <EmptyState
            title="No pending team claims"
            description="All claims assigned to your team have been reviewed."
          />
        )}
      </div>
    </div>
  );
}
