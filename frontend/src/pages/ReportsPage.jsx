import React, { useEffect, useState } from "react";
import { Download, FileSpreadsheet } from "lucide-react";
import { reportService } from "../services/reportService";
import { useLanguage } from "../context/LanguageContext";
import Badge from "../components/common/Badge";
import Button from "../components/common/Button";
import Skeleton from "../components/common/Skeleton";

export default function ReportsPage() {
  const { t } = useLanguage();
  const [empRows, setEmpRows] = useState([]);
  const [catRows, setCatRows] = useState([]);
  const [violRows, setViolRows] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      reportService.getEmployees(),
      reportService.getCategories(),
      reportService.getViolations(),
    ])
      .then(([e, c, v]) => {
        setEmpRows(e.employees || []);
        setCatRows(c.categories || []);
        setViolRows(v.violations || []);
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <Skeleton className="h-96" />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-[#273044]">{t("reports.title")}</h1>
          <p className="text-sm text-[#788195] mt-0.5">{t("reports.subtitle")}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <a href={reportService.exportCsvUrl()} download>
            <Button variant="outline">
              <FileSpreadsheet className="h-4 w-4" />
              {t("reports.exportCsv")}
            </Button>
          </a>
          <a href={reportService.exportPdfUrl()} download>
            <Button>
              <Download className="h-4 w-4" />
              {t("reports.exportPdf")}
            </Button>
          </a>
        </div>
      </div>

      {/* Employee-wise report */}
      <div className="soft-card p-5 space-y-3">
        <h2 className="text-sm font-semibold text-[#273044]">{t("reports.employeeSummary")}</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-[#E9EAF1] text-xs text-[#788195]">
              <tr>
                <th className="pb-2.5 font-medium">Employee</th>
                <th className="pb-2.5 font-medium">Dept</th>
                <th className="pb-2.5 font-medium">Claims</th>
                <th className="pb-2.5 font-medium">Claimed</th>
                <th className="pb-2.5 font-medium">Eligible</th>
                <th className="pb-2.5 font-medium">Excess</th>
                <th className="pb-2.5 font-medium">Non-Reimb</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E9EAF1]">
              {empRows.map((r) => (
                <tr key={r.employee_id}>
                  <td className="py-2.5 font-medium">{r.employee_name} ({r.employee_id})</td>
                  <td className="py-2.5 text-[#788195]">{r.department}</td>
                  <td className="py-2.5">{r.claim_count}</td>
                  <td className="py-2.5">₹{r.claimed_amount.toLocaleString("en-IN")}</td>
                  <td className="py-2.5 text-[#269B70] font-medium">₹{r.eligible_amount.toLocaleString("en-IN")}</td>
                  <td className="py-2.5 text-[#D69A37]">₹{r.excess_amount.toLocaleString("en-IN")}</td>
                  <td className="py-2.5 text-[#D96868]">₹{r.non_reimbursable_amount.toLocaleString("en-IN")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="soft-card p-5 space-y-3">
          <h2 className="text-sm font-semibold text-[#273044]">{t("reports.categorySummary")}</h2>
          <div className="space-y-2">
            {catRows.map((c) => (
              <div key={c.category} className="flex items-center justify-between rounded-xl bg-[#F8FAFC] px-3 py-2.5 border border-[#E9EAF1] text-sm">
                <span className="font-medium">{c.category} ({c.claim_count})</span>
                <span className="font-semibold">₹{c.claimed_amount.toLocaleString("en-IN")}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="soft-card p-5 space-y-3">
          <h2 className="text-sm font-semibold text-[#273044]">{t("reports.violationSummary")}</h2>
          <div className="space-y-2">
            {violRows.map((v, idx) => (
              <div key={idx} className="flex items-center justify-between rounded-xl bg-[#F8FAFC] px-3 py-2.5 border border-[#E9EAF1] text-sm">
                <div className="flex items-center gap-2">
                  <span className="font-bold text-[#7776C7]">{v.policy_id}</span>
                  <Badge status={v.outcome} />
                </div>
                <span className="text-xs font-semibold">{v.count} occurrence(s)</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
