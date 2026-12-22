import React, { useCallback, useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { Search, ShieldCheck } from "lucide-react";
import { claimsService } from "../services/claimsService";
import { useLanguage } from "../context/LanguageContext";
import { useAuth } from "../context/AuthContext";
import Badge from "../components/common/Badge";
import Button from "../components/common/Button";
import EmptyState from "../components/common/EmptyState";
import Skeleton from "../components/common/Skeleton";

export default function ClaimsPage() {
  const { t } = useLanguage();
  const { isFinance } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  const [claims, setClaims] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState(searchParams.get("status") || "");
  const [category, setCategory] = useState("");
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);

  const loadClaims = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await claimsService.list({
        search: search || undefined,
        status: status || undefined,
        category: category || undefined,
        page,
        per_page: 15,
      });
      setClaims(res.claims || []);
      setTotalPages(res.pages || 1);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [search, status, category, page]);

  useEffect(() => {
    loadClaims();
  }, [loadClaims]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-[#273044]">{t("claims.title")}</h1>
          <p className="text-sm text-[#788195] mt-0.5">{t("claims.subtitle")}</p>
        </div>
        <Button onClick={() => navigate("/employee/claims/new")}>{t("dashboard.uploadNewClaim")}</Button>
      </div>

      {/* Filters */}
      <div className="soft-card p-4 grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div className="relative">
          <Search className="h-4 w-4 text-[#788195] absolute left-3 top-3" />
          <input
            type="text"
            className="soft-input pl-9"
            placeholder={t("claims.searchPlaceholder")}
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1); }}
          />
        </div>
        <select
          className="soft-input"
          value={status}
          onChange={(e) => { setStatus(e.target.value); setPage(1); }}
        >
          <option value="">{t("claims.allStatuses")}</option>
          <option value="Within Policy">Within Policy</option>
          <option value="Over Limit">Over Limit</option>
          <option value="Needs Info">Needs Info</option>
          <option value="Possible Duplicate">Possible Duplicate</option>
          <option value="Not Reimbursable">Not Reimbursable</option>
          <option value="Pending">Pending Decision</option>
          <option value="Approved">Approved</option>
          <option value="Rejected">Rejected</option>
        </select>
        <select
          className="soft-input"
          value={category}
          onChange={(e) => { setCategory(e.target.value); setPage(1); }}
        >
          <option value="">{t("claims.allCategories")}</option>
          <option value="Hotel">Hotel</option>
          <option value="Meals">Meals</option>
          <option value="Client Meals">Client Meals</option>
          <option value="Local Travel">Local Travel</option>
          <option value="Intercity Travel">Intercity Travel</option>
          <option value="Laundry">Laundry</option>
        </select>
      </div>

      {loading ? (
        <Skeleton className="h-64" />
      ) : error ? (
        <div className="soft-card p-6 text-center space-y-3">
          <p className="text-sm text-[#D96868]">{error}</p>
          <Button onClick={loadClaims}>Retry</Button>
        </div>
      ) : claims.length === 0 ? (
        <EmptyState
          title="No matching claims"
          description="Try clearing your filters or upload a new receipt claim."
          action={<Button onClick={() => navigate("/employee/claims/new")}>{t("dashboard.uploadNewClaim")}</Button>}
        />
      ) : (
        <>
          {/* Desktop table */}
          <div className="hidden md:block soft-card overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-[#F8FAFC] border-b border-[#E9EAF1] text-xs text-[#788195]">
                  <tr>
                    <th className="px-4 py-3 font-medium">Claim ID</th>
                    <th className="px-4 py-3 font-medium">Employee</th>
                    <th className="px-4 py-3 font-medium">Date</th>
                    <th className="px-4 py-3 font-medium">City / Tier</th>
                    <th className="px-4 py-3 font-medium">Category</th>
                    <th className="px-4 py-3 font-medium">Claimed</th>
                    <th className="px-4 py-3 font-medium">Eligible</th>
                    <th className="px-4 py-3 font-medium">Audit</th>
                    <th className="px-4 py-3 font-medium">Decision</th>
                    <th className="px-4 py-3 font-medium text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E9EAF1]">
                  {claims.map((c) => (
                    <tr key={c.id} className="hover:bg-[#F8FAFC]">
                      <td className="px-4 py-3 font-semibold text-[#273044]">{c.claim_code}</td>
                      <td className="px-4 py-3">{c.employee_name}</td>
                      <td className="px-4 py-3 text-[#788195]">{c.expense_date || "-"}</td>
                      <td className="px-4 py-3 text-[#788195]">{c.city || "-"} {c.city_tier ? `(T${c.city_tier})` : ""}</td>
                      <td className="px-4 py-3">{c.category}</td>
                      <td className="px-4 py-3 font-medium">₹{c.claimed_amount.toLocaleString("en-IN")}</td>
                      <td className="px-4 py-3 font-medium text-[#269B70]">₹{c.eligible_amount.toLocaleString("en-IN")}</td>
                      <td className="px-4 py-3"><Badge status={c.audit_status} /></td>
                      <td className="px-4 py-3"><Badge status={c.final_decision} /></td>
                      <td className="px-4 py-3 text-right">
                        <Button variant="secondary" className="px-3 py-1.5 text-xs" onClick={() => navigate(isFinance ? `/finance/audit/${c.id}` : "/employee/claims")}>
                          <ShieldCheck className="h-3.5 w-3.5" />
                          {t("claims.viewAudit")}
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Mobile cards */}
          <div className="md:hidden space-y-3">
            {claims.map((c) => (
              <div key={c.id} className="soft-card p-4 space-y-2.5">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-sm text-[#273044]">{c.claim_code}</span>
                  <Badge status={c.audit_status} />
                </div>
                <p className="text-sm font-medium text-[#273044]">{c.employee_name} • {c.category}</p>
                <p className="text-xs text-[#788195]">{c.expense_date || "-"} • {c.city || "-"}</p>
                <div className="flex items-center justify-between pt-2 border-t border-[#E9EAF1]">
                  <div>
                    <span className="text-xs text-[#788195]">Claimed: </span>
                    <span className="text-sm font-bold">₹{c.claimed_amount.toLocaleString("en-IN")}</span>
                  </div>
                  <Button variant="secondary" className="px-3 py-1.5 text-xs" onClick={() => navigate(isFinance ? `/finance/audit/${c.id}` : "/employee/claims")}>
                    {t("claims.viewAudit")}
                  </Button>
                </div>
              </div>
            ))}
          </div>

          {/* Pagination */}
          {totalPages > 1 && (
            <div className="flex items-center justify-center gap-2">
              <Button variant="outline" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Prev</Button>
              <span className="text-xs text-[#788195]">Page {page} of {totalPages}</span>
              <Button variant="outline" disabled={page >= totalPages} onClick={() => setPage((p) => p + 1)}>Next</Button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
