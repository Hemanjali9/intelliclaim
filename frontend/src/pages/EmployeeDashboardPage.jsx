import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  FileText,
  Clock,
  CheckCircle2,
  XCircle,
  UploadCloud,
  AlertCircle,
  IndianRupee,
  Bell,
  ArrowRight,
  FileEdit,
} from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";
import { useAuth } from "../context/AuthContext";
import { employeeService } from "../services/authService";
import { useToast } from "../components/common/Toast";
import Skeleton from "../components/common/Skeleton";
import Badge from "../components/common/Badge";
import EmptyState from "../components/common/EmptyState";

const formatINR = (v) =>
  `₹${Number(v || 0).toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;

export default function EmployeeDashboardPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    employeeService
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
          {[...Array(8)].map((_, i) => (
            <Skeleton key={i} className="h-24" />
          ))}
        </div>
        <Skeleton className="h-72" />
      </div>
    );
  }

  const s = data?.summary || {};
  const cards = [
    { label: "Total Claims", value: s.total_claims || 0, icon: FileText, color: "text-[#7776C7] bg-[#F0EDFF]" },
    { label: "Draft Claims", value: s.draft_claims || 0, icon: FileEdit, color: "text-slate-600 bg-slate-100" },
    { label: "Submitted", value: s.submitted_claims || 0, icon: UploadCloud, color: "text-blue-600 bg-blue-50" },
    { label: "Pending Review", value: s.pending_review || 0, icon: Clock, color: "text-amber-600 bg-amber-50" },
    { label: "Approved", value: s.approved_claims || 0, icon: CheckCircle2, color: "text-emerald-600 bg-emerald-50" },
    { label: "Rejected", value: s.rejected_claims || 0, icon: XCircle, color: "text-red-600 bg-red-50" },
    { label: "Total Claimed", value: formatINR(s.total_claimed_amount), icon: IndianRupee, color: "text-[#7776C7] bg-[#F0EDFF]" },
    { label: "Total Approved", value: formatINR(s.total_approved_amount), icon: CheckCircle2, color: "text-emerald-600 bg-emerald-50" },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-white rounded-2xl border border-[#E9EAF1] p-6">
        <div>
          <h1 className="text-2xl font-bold text-[#273044]">
            Welcome back, {user?.full_name?.split(" ")[0] || "Employee"}
          </h1>
          <p className="text-sm text-[#788195] mt-1">
            {user?.employee_id ? `${user.employee_id} · ` : ""}
            {user?.department || "Meridian Services"} — Track and submit your expense claims with automatic AI extraction.
          </p>
        </div>
        <Link
          to="/employee/claims/new"
          className="inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-[#7776C7] hover:bg-[#6665b8] text-white text-sm font-semibold shadow-sm transition shrink-0"
        >
          <UploadCloud className="h-4 w-4" />
          New Expense Claim
        </Link>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {cards.map(({ label, value, icon: Icon, color }) => (
          <div
            key={label}
            className="bg-white rounded-2xl border border-[#E9EAF1] p-4 flex items-center gap-3.5"
          >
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

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white rounded-2xl border border-[#E9EAF1] p-6">
          <h2 className="text-base font-bold text-[#273044] mb-4">Monthly Expense Summary</h2>
          {data?.monthly_trend?.length ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.monthly_trend}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E9EAF1" />
                  <XAxis dataKey="month" tick={{ fontSize: 12, fill: "#788195" }} />
                  <YAxis tick={{ fontSize: 12, fill: "#788195" }} />
                  <Tooltip formatter={(val) => formatINR(val)} />
                  <Bar dataKey="claimed" name="Claimed" fill="#7776C7" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="approved" name="Approved" fill="#10B981" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <EmptyState
              title="No expense trends yet"
              description="Submit your first expense claim to see monthly summaries."
            />
          )}
        </div>

        <div className="bg-white rounded-2xl border border-[#E9EAF1] p-6 flex flex-col">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-bold text-[#273044] flex items-center gap-2">
              <AlertCircle className="h-4 w-4 text-amber-500" />
              Pending Actions
            </h2>
          </div>
          {data?.pending_actions?.length ? (
            <div className="space-y-3 flex-1">
              {data.pending_actions.map((a) => (
                <Link
                  key={a.claim_id}
                  to={`/employee/claims`}
                  className="block p-3 rounded-xl border border-amber-200 bg-amber-50/60 hover:bg-amber-50 transition"
                >
                  <p className="text-sm font-semibold text-[#273044]">{a.title}</p>
                  <p className="text-xs text-[#788195] mt-0.5">{formatINR(a.amount)}</p>
                </Link>
              ))}
            </div>
          ) : (
            <p className="text-sm text-[#788195] my-auto text-center py-6">
              All caught up! No pending actions right now.
            </p>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white rounded-2xl border border-[#E9EAF1] p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-bold text-[#273044]">Recent Claims</h2>
            <Link
              to="/employee/claims"
              className="text-xs font-semibold text-[#7776C7] inline-flex items-center gap-1 hover:underline"
            >
              View all <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
          {data?.recent_claims?.length ? (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-xs text-[#788195] border-b border-[#E9EAF1]">
                    <th className="pb-2.5 pr-4">Claim ID</th>
                    <th className="pb-2.5 pr-4">Category</th>
                    <th className="pb-2.5 pr-4">Date</th>
                    <th className="pb-2.5 pr-4 text-right">Amount</th>
                    <th className="pb-2.5">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E9EAF1]">
                  {data.recent_claims.map((c) => (
                    <tr key={c.id} className="hover:bg-[#F8FAFC]">
                      <td className="py-3 pr-4 font-semibold text-[#273044]">{c.claim_code}</td>
                      <td className="py-3 pr-4 text-[#788195]">{c.category}</td>
                      <td className="py-3 pr-4 text-[#788195]">{c.expense_date || c.submission_date}</td>
                      <td className="py-3 pr-4 text-right font-semibold text-[#273044]">
                        {formatINR(c.claimed_amount)}
                      </td>
                      <td className="py-3">
                        <Badge value={c.final_decision !== "Pending" ? c.final_decision : c.audit_status} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <EmptyState
              title="No claims submitted yet"
              description="Upload a receipt to automatically create and submit your first claim."
            />
          )}
        </div>

        <div className="bg-white rounded-2xl border border-[#E9EAF1] p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-bold text-[#273044] flex items-center gap-2">
              <Bell className="h-4 w-4 text-[#7776C7]" />
              Notifications
            </h2>
            <Link to="/employee/notifications" className="text-xs font-semibold text-[#7776C7] hover:underline">
              See all
            </Link>
          </div>
          {data?.notifications?.length ? (
            <div className="space-y-3">
              {data.notifications.map((n) => (
                <div
                  key={n.id}
                  className={`p-3 rounded-xl border ${
                    n.is_read ? "border-[#E9EAF1] bg-[#F8FAFC]" : "border-[#7776C7]/30 bg-[#F0EDFF]/40"
                  }`}
                >
                  <p className="text-xs font-semibold text-[#273044]">{n.title}</p>
                  <p className="text-xs text-[#788195] mt-0.5 line-clamp-2">{n.message}</p>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-[#788195] text-center py-6">No notifications yet.</p>
          )}
        </div>
      </div>
    </div>
  );
}
