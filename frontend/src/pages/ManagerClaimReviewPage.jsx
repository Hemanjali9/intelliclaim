import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ArrowLeft,
  CheckCircle2,
  XCircle,
  MessageSquare,
  FileText,
  ShieldCheck,
  Clock,
} from "lucide-react";
import { getReceiptFileUrl } from "../services/api";
import { managerService } from "../services/authService";
import { useToast } from "../components/common/Toast";
import Skeleton from "../components/common/Skeleton";
import Badge from "../components/common/Badge";

const formatINR = (v) =>
  `₹${Number(v || 0).toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;

export default function ManagerClaimReviewPage() {
  const { claimId } = useParams();
  const { showToast } = useToast();
  const [claim, setClaim] = useState(null);
  const [loading, setLoading] = useState(true);
  const [notes, setNotes] = useState("");
  const [reason, setReason] = useState("");
  const [infoMsg, setInfoMsg] = useState("");
  const [acting, setActing] = useState(false);

  const load = () => {
    setLoading(true);
    managerService
      .getClaim(claimId)
      .then((res) => setClaim(res.claim))
      .catch((err) => showToast(err.message, "error"))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [claimId]);

  const handleApprove = async () => {
    setActing(true);
    try {
      const res = await managerService.approve(claimId, notes);
      setClaim(res.claim);
      setNotes("");
      showToast("Claim approved and sent to Finance Executive for final review.", "success");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setActing(false);
    }
  };

  const handleReject = async () => {
    if (!reason.trim()) {
      showToast("Please enter a rejection reason.", "warning");
      return;
    }
    setActing(true);
    try {
      const res = await managerService.reject(claimId, reason.trim(), notes);
      setClaim(res.claim);
      setReason("");
      showToast("Claim rejected.", "info");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setActing(false);
    }
  };

  const handleRequestInfo = async () => {
    if (!infoMsg.trim()) {
      showToast("Please enter what additional information is needed.", "warning");
      return;
    }
    setActing(true);
    try {
      const res = await managerService.requestInfo(claimId, infoMsg.trim());
      setClaim(res.claim);
      setInfoMsg("");
      showToast("Information request sent to employee.", "success");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setActing(false);
    }
  };

  if (loading) return <Skeleton className="h-96" />;
  if (!claim) return <div className="p-6 bg-white rounded-2xl border border-[#E9EAF1]">Claim not found or not assigned to your team.</div>;

  const isDecided = claim.final_decision === "Approved" || claim.final_decision === "Rejected";
  const alreadyApproved = claim.manager_approval_status === "Approved";

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <Link to="/manager/dashboard" className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#788195] hover:text-[#273044] mb-1">
            <ArrowLeft className="h-3.5 w-3.5" /> Back to Manager Dashboard
          </Link>
          <h1 className="text-2xl font-bold text-[#273044]">{claim.claim_code} — {claim.employee_name}</h1>
          <p className="text-sm text-[#788195]">
            {claim.employee_id} • {claim.category} • {claim.city || "No city"} • {claim.expense_date || claim.submission_date}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Badge value={claim.audit_status} />
          <Badge value={`Manager: ${claim.manager_approval_status}`} />
          <Badge value={claim.final_decision} />
        </div>
      </div>

      {/* Financial summary */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          ["Claimed", formatINR(claim.claimed_amount)],
          ["Eligible", formatINR(claim.eligible_amount)],
          ["Excess", formatINR(claim.excess_amount)],
          ["Non-Reimbursable", formatINR(claim.non_reimbursable_amount)],
        ].map(([label, val]) => (
          <div key={label} className="bg-white rounded-2xl border border-[#E9EAF1] p-4">
            <p className="text-xs text-[#788195]">{label}</p>
            <p className="text-lg font-bold text-[#273044] mt-0.5">{val}</p>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left: Receipts */}
        <div className="lg:col-span-5 space-y-4">
          <div className="bg-white rounded-2xl border border-[#E9EAF1] p-5 space-y-4">
            <h2 className="text-sm font-bold text-[#273044] flex items-center gap-2">
              <FileText className="h-4 w-4 text-[#7776C7]" /> Uploaded Receipts ({claim.receipts?.length || 0})
            </h2>
            {claim.receipts?.length ? claim.receipts.map((rec) => {
              const isImg = ["png", "jpg", "jpeg"].includes((rec.file_type || "").toLowerCase());
              const ext = rec.effective_extraction;
              return (
                <div key={rec.id} className="rounded-xl border border-[#E9EAF1] p-3 space-y-2 bg-[#F8FAFC]">
                  <p className="text-xs font-semibold text-[#273044] truncate">{rec.original_filename}</p>
                  {isImg ? (
                    <img src={getReceiptFileUrl(rec.id)} alt={rec.original_filename} className="w-full max-h-64 object-contain rounded-lg bg-white border border-[#E9EAF1]" />
                  ) : (
                    <a href={getReceiptFileUrl(rec.id)} target="_blank" rel="noreferrer" className="inline-flex text-xs font-semibold text-[#7776C7] hover:underline">
                      Open PDF Receipt
                    </a>
                  )}
                  {ext && (
                    <div className="text-xs text-[#788195] space-y-0.5 pt-1">
                      <p><strong className="text-[#273044]">Vendor:</strong> {ext.vendor_name || "—"}</p>
                      <p><strong className="text-[#273044]">Bill #:</strong> {ext.bill_number || "—"}</p>
                      <p><strong className="text-[#273044]">Total:</strong> {ext.total_amount != null ? formatINR(ext.total_amount) : "—"}</p>
                    </div>
                  )}
                </div>
              );
            }) : (
              <p className="text-xs text-[#788195]">No receipt attachments.</p>
            )}
          </div>
        </div>

        {/* Right: Policy Audit + Actions + History */}
        <div className="lg:col-span-7 space-y-4">
          <div className="bg-white rounded-2xl border border-[#E9EAF1] p-5 space-y-3">
            <h2 className="text-sm font-bold text-[#273044] flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-[#7776C7]" /> Policy Audit Findings
            </h2>
            {claim.latest_audit_run?.results?.length ? (
              <div className="space-y-2">
                {claim.latest_audit_run.results.map((ar) => (
                  <div key={ar.id} className="rounded-xl border border-[#E9EAF1] p-3 text-xs space-y-1">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-bold text-[#273044]">{ar.policy_id}</span>
                      <Badge value={ar.outcome} />
                    </div>
                    <p className="text-[#788195]">{ar.explanation}</p>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-xs text-[#788195]">No policy audit findings recorded.</p>
            )}
          </div>

          {!isDecided && !alreadyApproved && (
            <div className="bg-white rounded-2xl border border-[#E9EAF1] p-5 space-y-4">
              <h2 className="text-sm font-bold text-[#273044]">Manager Decision</h2>
              <textarea
                rows={2}
                className="soft-input"
                placeholder="Optional approval note..."
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
              />
              <button
                onClick={handleApprove}
                disabled={acting}
                className="w-full py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 disabled:opacity-60 text-white text-sm font-semibold inline-flex items-center justify-center gap-2 min-h-[44px]"
              >
                <CheckCircle2 className="h-4 w-4" /> Approve &amp; Forward to Finance
              </button>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2 border-t border-[#E9EAF1]">
                <div className="space-y-2">
                  <input className="soft-input" placeholder="Rejection reason (required)" value={reason} onChange={(e) => setReason(e.target.value)} />
                  <button
                    onClick={handleReject}
                    disabled={acting}
                    className="w-full py-2 rounded-xl bg-red-600 hover:bg-red-700 disabled:opacity-60 text-white text-xs font-semibold inline-flex items-center justify-center gap-1.5 min-h-[40px]"
                  >
                    <XCircle className="h-4 w-4" /> Reject Claim
                  </button>
                </div>
                <div className="space-y-2">
                  <input className="soft-input" placeholder="Question for employee (required)" value={infoMsg} onChange={(e) => setInfoMsg(e.target.value)} />
                  <button
                    onClick={handleRequestInfo}
                    disabled={acting}
                    className="w-full py-2 rounded-xl bg-amber-600 hover:bg-amber-700 disabled:opacity-60 text-white text-xs font-semibold inline-flex items-center justify-center gap-1.5 min-h-[40px]"
                  >
                    <MessageSquare className="h-4 w-4" /> Request Info
                  </button>
                </div>
              </div>
            </div>
          )}

          {alreadyApproved && !isDecided && (
            <div className="rounded-2xl bg-emerald-50 border border-emerald-200 p-4 text-sm text-emerald-800 font-medium">
              You have approved this claim. It is now pending final review by the Finance Executive.
            </div>
          )}

          <div className="bg-white rounded-2xl border border-[#E9EAF1] p-5 space-y-2">
            <h2 className="text-sm font-bold text-[#273044] flex items-center gap-2">
              <Clock className="h-4 w-4 text-[#7776C7]" /> Audit Trail
            </h2>
            <div className="space-y-2 max-h-60 overflow-y-auto">
              {(claim.history || []).map((h) => (
                <div key={h.id} className="text-xs border-b border-[#E9EAF1] pb-2 last:border-0">
                  <p className="font-semibold text-[#273044]">{h.action} — <span className="font-normal text-[#788195]">{h.actor}</span></p>
                  {h.details && <p className="text-[#788195]">{h.details}</p>}
                  <p className="text-[11px] text-[#788195]">{h.created_at ? new Date(h.created_at).toLocaleString() : ""}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
