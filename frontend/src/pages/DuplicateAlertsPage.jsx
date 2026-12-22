import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AlertTriangle, ExternalLink } from "lucide-react";
import api from "../services/api";
import { useToast } from "../components/common/Toast";
import Skeleton from "../components/common/Skeleton";
import EmptyState from "../components/common/EmptyState";

export default function DuplicateAlertsPage() {
  const { showToast } = useToast();
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get("/api/dashboard/duplicates")
      .then((r) => setRows(r.data.duplicates || []))
      .catch((err) => showToast(err.message, "error"))
      .finally(() => setLoading(false));
  }, [showToast]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#273044] flex items-center gap-2">
          <AlertTriangle className="h-6 w-6 text-amber-500" />
          Duplicate Receipt Alerts
        </h1>
        <p className="text-sm text-[#788195] mt-1">
          Possible duplicates detected by bill number, vendor/date/amount, SHA-256 hash, or perceptual image similarity.
        </p>
      </div>

      {loading ? (
        <Skeleton className="h-64" />
      ) : rows.length === 0 ? (
        <EmptyState
          title="No duplicate alerts"
          description="No possible duplicate receipts are currently flagged."
        />
      ) : (
        <div className="bg-white rounded-2xl border border-[#E9EAF1] overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-[#788195] border-b border-[#E9EAF1] bg-[#F8FAFC]">
                <th className="px-4 py-3">Claim</th>
                <th className="px-4 py-3">Matches</th>
                <th className="px-4 py-3">Vendor / Bill</th>
                <th className="px-4 py-3">Date</th>
                <th className="px-4 py-3 text-right">Amount</th>
                <th className="px-4 py-3">Reason</th>
                <th className="px-4 py-3">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E9EAF1]">
              {rows.map((d) => (
                <tr key={d.id} className="hover:bg-[#F8FAFC]">
                  <td className="px-4 py-3 font-semibold text-[#273044]">{d.claim_code || `#${d.claim_id}`}</td>
                  <td className="px-4 py-3 text-[#788195]">{d.matching_claim_code || "—"}</td>
                  <td className="px-4 py-3">
                    <p className="font-medium text-[#273044]">{d.vendor_name || "Unknown"}</p>
                    <p className="text-xs text-[#788195]">{d.bill_number || "No bill #"}</p>
                  </td>
                  <td className="px-4 py-3 text-[#788195]">{d.receipt_date || "—"}</td>
                  <td className="px-4 py-3 text-right font-semibold text-[#273044]">
                    {d.amount != null ? `₹${Number(d.amount).toLocaleString("en-IN")}` : "—"}
                  </td>
                  <td className="px-4 py-3 text-xs text-amber-700">{d.match_reason}</td>
                  <td className="px-4 py-3">
                    <Link
                      to={`/finance/audit/${d.claim_id}`}
                      className="inline-flex items-center gap-1 text-xs font-semibold text-[#7776C7] hover:underline"
                    >
                      Review <ExternalLink className="h-3.5 w-3.5" />
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
