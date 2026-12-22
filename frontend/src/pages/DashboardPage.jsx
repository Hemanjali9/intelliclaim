import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  FileBarChart2,
  FileText,
  IndianRupee,
  PlusCircle,
  ShieldAlert,
  XCircle,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { dashboardService } from "../services/dashboardService";
import { useLanguage } from "../context/LanguageContext";
import Badge from "../components/common/Badge";
import Button from "../components/common/Button";
import Skeleton from "../components/common/Skeleton";

const PIE_COLORS = ["#7776C7", "#69A9A2", "#D69A37", "#D96868", "#3B6FD8", "#8B5CF6"];

export default function DashboardPage() {
  const { t } = useLanguage();
  const navigate = useNavigate();
  const [summary, setSummary] = useState(null);
  const [charts, setCharts] = useState(null);
  const [recent, setRecent] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [s, c, r] = await Promise.all([
        dashboardService.getSummary(),
        dashboardService.getCharts(),
        dashboardService.getRecentClaims(),
      ]);
      setSummary(s);
      setCharts(c);
      setRecent(r.claims || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-24" />
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <Skeleton className="h-28" />
          <Skeleton className="h-28" />
          <Skeleton className="h-28" />
          <Skeleton className="h-28" />
        </div>
        <Skeleton className="h-72" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="soft-card p-6 text-center">
        <p className="text-sm text-[#D96868] mb-3">{error}</p>
        <Button onClick={loadData}>Retry</Button>
      </div>
    );
  }

  const statCards = [
    { label: t("dashboard.totalClaims"), value: summary?.total_claims ?? 0, icon: FileText, bg: "bg-[#F0EDFF]", color: "text-[#7776C7]" },
    { label: t("dashboard.pendingClaims"), value: summary?.pending_claims ?? 0, icon: Clock, bg: "bg-[#EAF3FF]", color: "text-[#3B6FD8]" },
    { label: t("dashboard.approvedClaims"), value: summary?.approved_claims ?? 0, icon: CheckCircle2, bg: "bg-[#E8F7F0]", color: "text-[#269B70]" },
    { label: t("dashboard.flaggedClaims"), value: summary?.flagged_claims ?? 0, icon: AlertTriangle, bg: "bg-[#FFF1E8]", color: "text-[#D69A37]" },
    { label: t("dashboard.rejectedClaims"), value: summary?.rejected_claims ?? 0, icon: XCircle, bg: "bg-[#FCEEF3]", color: "text-[#D96868]" },
    { label: t("dashboard.totalClaimed"), value: `₹${(summary?.total_claimed_amount ?? 0).toLocaleString("en-IN")}`, icon: IndianRupee, bg: "bg-[#F0EDFF]", color: "text-[#7776C7]" },
    { label: t("dashboard.totalApproved"), value: `₹${(summary?.total_approved_amount ?? 0).toLocaleString("en-IN")}`, icon: ShieldAlert, bg: "bg-[#E8F7F0]", color: "text-[#269B70]" },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-[#273044]">{t("dashboard.title")}</h1>
          <p className="text-sm text-[#788195] mt-0.5">{t("dashboard.subtitle")}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button onClick={() => navigate("/employee/claims/new")}>
            <PlusCircle className="h-4 w-4" />
            {t("dashboard.uploadNewClaim")}
          </Button>
          <Button variant="outline" onClick={() => navigate("/finance/reports")}>
            <FileBarChart2 className="h-4 w-4" />
            {t("dashboard.generateReport")}
          </Button>
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {statCards.map((card) => {
          const Icon = card.icon;
          return (
            <div key={card.label} className="soft-card p-4 flex items-center gap-4">
              <div className={`h-11 w-11 rounded-xl ${card.bg} ${card.color} flex items-center justify-center shrink-0`}>
                <Icon className="h-5 w-5" />
              </div>
              <div className="min-w-0">
                <p className="text-xs font-medium text-[#788195] truncate">{card.label}</p>
                <p className="text-xl font-bold text-[#273044] mt-0.5">{card.value}</p>
              </div>
            </div>
          );
        })}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="soft-card p-5">
          <h2 className="text-sm font-semibold text-[#273044] mb-4">{t("dashboard.monthlyTrend")}</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts?.monthly_trend || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E9EAF1" />
                <XAxis dataKey="month" tick={{ fontSize: 12, fill: "#788195" }} />
                <YAxis tick={{ fontSize: 12, fill: "#788195" }} />
                <Tooltip />
                <Bar dataKey="claimed" name="Claimed (₹)" fill="#7776C7" radius={[6, 6, 0, 0]} />
                <Bar dataKey="eligible" name="Eligible (₹)" fill="#69A9A2" radius={[6, 6, 0, 0]} />
                <Bar dataKey="approved" name="Approved (₹)" fill="#269B70" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="soft-card p-5">
          <h2 className="text-sm font-semibold text-[#273044] mb-4">{t("dashboard.categoryDist")}</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={charts?.category_distribution || []}
                  dataKey="amount"
                  nameKey="category"
                  cx="50%"
                  cy="50%"
                  outerRadius={82}
                  label={({ category }) => category}
                >
                  {(charts?.category_distribution || []).map((entry, idx) => (
                    <Cell key={entry.category} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip formatter={(val) => `₹${Number(val).toLocaleString("en-IN")}`} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Violation Distribution & Quick Actions */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="soft-card p-5 lg:col-span-2">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-semibold text-[#273044]">{t("dashboard.recentClaims")}</h2>
            <button onClick={() => navigate("/finance/claims")} className="text-xs font-medium text-[#7776C7] hover:underline">
              View all
            </button>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-[#E9EAF1] text-xs text-[#788195]">
                  <th className="pb-2.5 font-medium">Claim ID</th>
                  <th className="pb-2.5 font-medium">Employee</th>
                  <th className="pb-2.5 font-medium">Date</th>
                  <th className="pb-2.5 font-medium">Amount</th>
                  <th className="pb-2.5 font-medium">Audit</th>
                  <th className="pb-2.5 font-medium text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E9EAF1]">
                {recent.map((c) => (
                  <tr key={c.id} className="hover:bg-[#F8FAFC]">
                    <td className="py-3 font-medium text-[#273044]">{c.claim_code}</td>
                    <td className="py-3 text-[#273044]">{c.employee_name}</td>
                    <td className="py-3 text-[#788195]">{c.expense_date || "-"}</td>
                    <td className="py-3 font-medium">₹{c.claimed_amount.toLocaleString("en-IN")}</td>
                    <td className="py-3"><Badge status={c.audit_status} /></td>
                    <td className="py-3 text-right">
                      <button
                        onClick={() => navigate(`/finance/audit/${c.id}`)}
                        className="text-xs font-semibold text-[#7776C7] hover:underline"
                      >
                        View
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="soft-card p-5 space-y-4">
          <h2 className="text-sm font-semibold text-[#273044]">{t("dashboard.violationDist")}</h2>
          <div className="space-y-2.5">
            {(charts?.violation_distribution || []).length === 0 ? (
              <p className="text-xs text-[#788195]">No policy violations recorded.</p>
            ) : (
              charts.violation_distribution.map((v) => (
                <div key={v.outcome} className="flex items-center justify-between rounded-xl bg-[#F8FAFC] px-3 py-2 border border-[#E9EAF1]">
                  <Badge status={v.outcome} />
                  <span className="text-sm font-bold text-[#273044]">{v.count}</span>
                </div>
              ))
            )}
          </div>
          <div className="pt-2 border-t border-[#E9EAF1] space-y-2">
            <p className="text-xs font-semibold text-[#788195] uppercase">{t("dashboard.quickActions")}</p>
            <Button variant="secondary" className="w-full justify-start" onClick={() => navigate("/finance/claims?status=Pending")}>
              {t("dashboard.reviewPending")}
            </Button>
            <Button variant="outline" className="w-full justify-start" onClick={() => navigate("/finance/policies")}>
              {t("nav.policies")}
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}
