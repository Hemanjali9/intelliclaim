import React, { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  AlertTriangle,
  CheckCircle2,
  FileWarning,
  RefreshCw,
  Save,
  ShieldAlert,
  XCircle,
} from "lucide-react";
import { claimsService } from "../services/claimsService";
import { receiptService } from "../services/receiptService";
import { auditService } from "../services/auditService";
import { getReceiptFileUrl } from "../services/api";
import { useLanguage } from "../context/LanguageContext";
import { useToast } from "../components/common/Toast";
import Badge from "../components/common/Badge";
import Button from "../components/common/Button";
import Modal from "../components/common/Modal";
import Skeleton from "../components/common/Skeleton";
import EmptyState from "../components/common/EmptyState";

export default function AuditPage() {
  const { claimId } = useParams();
  const navigate = useNavigate();
  const { t } = useLanguage();
  const { showToast } = useToast();

  const [claim, setClaim] = useState(null);
  const [allClaims, setAllClaims] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  // Editable receipt extraction state
  const [editExt, setEditExt] = useState(null);
  const [activeReceiptId, setActiveReceiptId] = useState(null);

  // Modals
  const [rejectOpen, setRejectOpen] = useState(false);
  const [rejectReason, setRejectReason] = useState("");
  const [infoOpen, setInfoOpen] = useState(false);
  const [infoMsg, setInfoMsg] = useState("");
  const [noteOpen, setNoteOpen] = useState(false);
  const [noteMsg, setNoteMsg] = useState("");

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const listRes = await claimsService.list({ per_page: 50 });
      const list = listRes.claims || [];
      setAllClaims(list);

      const targetId = claimId || (list[0]?.id ? String(list[0].id) : null);
      if (!targetId) {
        setClaim(null);
        setLoading(false);
        return;
      }

      const res = await claimsService.getById(targetId);
      setClaim(res.claim);
      const firstRec = res.claim?.receipts?.[0];
      if (firstRec) {
        setActiveReceiptId(firstRec.id);
        setEditExt(firstRec.effective_extraction || {
          vendor_name: "",
          bill_number: "",
          receipt_date: res.claim.expense_date || "",
          total_amount: res.claim.claimed_amount || "",
          amount_before_gst: "",
          gst_amount: "",
          company_gstin: "",
          employee_name: res.claim.employee_name || "",
          city: res.claim.city || "",
          num_nights: res.claim.trip_nights || "",
          breakfast_included: false,
          prior_approval_ref: "",
          amount_in_words: "",
        });
      } else {
        setActiveReceiptId(null);
        setEditExt(null);
      }
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setLoading(false);
    }
  }, [claimId, showToast]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleSaveCorrection = async () => {
    if (!activeReceiptId || !editExt) return;
    setBusy(true);
    try {
      await receiptService.correct(activeReceiptId, editExt);
      showToast("Corrections saved and claim re-audited.", "success");
      await loadData();
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setBusy(false);
    }
  };

  const handleAction = async (fn, successMsg) => {
    setBusy(true);
    try {
      await fn();
      showToast(successMsg, "success");
      await loadData();
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <Skeleton className="h-96" />;
  if (!claim) return <EmptyState title="No claims available to audit" action={<Button onClick={() => navigate("/employee/claims/new")}>Upload Claim</Button>} />;

  const activeReceipt = claim.receipts?.find((r) => r.id === activeReceiptId);

  return (
    <div className="space-y-6">
      {/* Header + Claim Selector */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <div className="flex items-center gap-2.5 flex-wrap">
            <h1 className="text-2xl font-bold text-[#273044]">{claim.claim_code}</h1>
            <Badge status={claim.audit_status} />
            <Badge status={claim.final_decision} />
          </div>
          <p className="text-sm text-[#788195] mt-0.5">
            {claim.employee_name} ({claim.employee_id}) • {claim.city || "-"} {claim.city_tier ? `(Tier ${claim.city_tier})` : ""} • {claim.expense_date || "No Date"}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <select
            className="soft-input w-auto text-xs"
            value={claim.id}
            onChange={(e) => navigate(`/finance/audit/${e.target.value}`)}
          >
            {allClaims.map((c) => (
              <option key={c.id} value={c.id}>
                {c.claim_code} — {c.employee_name} (₹{c.claimed_amount})
              </option>
            ))}
          </select>
          <Button variant="outline" loading={busy} onClick={() => handleAction(() => auditService.reAudit(claim.id), "Claim re-audited.")}>
            <RefreshCw className="h-4 w-4" />
            {t("audit.reAudit")}
          </Button>
        </div>
      </div>

      {/* Financial Breakdown */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="soft-card p-4">
          <p className="text-xs text-[#788195]">{t("audit.claimed")}</p>
          <p className="text-xl font-bold text-[#273044] mt-1">₹{claim.claimed_amount.toLocaleString("en-IN")}</p>
        </div>
        <div className="soft-card p-4 bg-[#E8F7F0]/40">
          <p className="text-xs text-[#269B70]">{t("audit.eligible")}</p>
          <p className="text-xl font-bold text-[#269B70] mt-1">₹{claim.eligible_amount.toLocaleString("en-IN")}</p>
        </div>
        <div className="soft-card p-4 bg-[#FFF1E8]/40">
          <p className="text-xs text-[#D69A37]">{t("audit.excess")}</p>
          <p className="text-xl font-bold text-[#D69A37] mt-1">₹{claim.excess_amount.toLocaleString("en-IN")}</p>
        </div>
        <div className="soft-card p-4 bg-[#FCEEF3]/40">
          <p className="text-xs text-[#D96868]">{t("audit.nonReimbursable")}</p>
          <p className="text-xl font-bold text-[#D96868] mt-1">₹{claim.non_reimbursable_amount.toLocaleString("en-IN")}</p>
        </div>
      </div>

      {/* Duplicate Warnings */}
      {claim.duplicate_matches?.length > 0 && (
        <div className="rounded-2xl border border-[#F6CEDB] bg-[#FCEEF3] p-4 space-y-2">
          <div className="flex items-center gap-2 text-[#D96868] font-semibold text-sm">
            <ShieldAlert className="h-5 w-5" />
            <span>{t("audit.duplicateWarnings")} ({claim.duplicate_matches.length})</span>
          </div>
          {claim.duplicate_matches.map((dm) => (
            <p key={dm.id} className="text-xs text-[#273044]">
              Matches Claim #{dm.matching_claim_id} — {dm.match_reason}
              {dm.similarity_score ? ` (Similarity: ${(dm.similarity_score * 100).toFixed(1)}%)` : ""}
            </p>
          ))}
        </div>
      )}

      {/* Receipt Preview & Editable Fields */}
      {activeReceipt && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-5 soft-card p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-[#273044]">{t("audit.receiptPreview")}</h2>
              {claim.receipts.length > 1 && (
                <select
                  className="rounded-lg border border-[#E9EAF1] px-2 py-1 text-xs"
                  value={activeReceiptId}
                  onChange={(e) => {
                    const id = Number(e.target.value);
                    setActiveReceiptId(id);
                    const rec = claim.receipts.find((r) => r.id === id);
                    setEditExt(rec?.effective_extraction || {});
                  }}
                >
                  {claim.receipts.map((r) => (
                    <option key={r.id} value={r.id}>{r.original_filename}</option>
                  ))}
                </select>
              )}
            </div>

            {activeReceipt.file_type === "pdf" ? (
              <iframe
                src={getReceiptFileUrl(activeReceipt.id)}
                title="Receipt PDF"
                className="w-full h-72 rounded-xl border border-[#E9EAF1]"
              />
            ) : (
              <img
                src={getReceiptFileUrl(activeReceipt.id)}
                alt={activeReceipt.original_filename}
                className="w-full max-h-72 object-contain rounded-xl border border-[#E9EAF1] bg-[#F8FAFC]"
              />
            )}

            <div className="space-y-2">
              <p className="text-xs font-semibold text-[#788195]">
                {t("audit.originalOcr")} ({activeReceipt.detected_language || "Unknown"})
              </p>
              <pre className="text-xs bg-[#F8FAFC] border border-[#E9EAF1] rounded-xl p-3 max-h-36 overflow-y-auto whitespace-pre-wrap">
                {activeReceipt.original_ocr_text || "No OCR text recorded."}
              </pre>
            </div>

            {activeReceipt.translated_text && (
              <div className="space-y-1">
                <p className="text-xs font-semibold text-[#788195]">{t("audit.translatedText")}</p>
                <pre className="text-xs bg-[#EAF3FF]/50 border border-[#C9DDFB] rounded-xl p-3 max-h-32 overflow-y-auto whitespace-pre-wrap">
                  {activeReceipt.translated_text}
                </pre>
              </div>
            )}
          </div>

          <div className="lg:col-span-7 soft-card p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-[#273044]">{t("audit.extractedFields")}</h2>
              {editExt?.missing_fields?.length > 0 && (
                <span className="inline-flex items-center gap-1 text-xs text-[#D69A37] font-medium">
                  <FileWarning className="h-4 w-4" />
                  Missing: {editExt.missing_fields.join(", ")}
                </span>
              )}
            </div>

            {editExt && (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs text-[#788195] mb-1">Vendor Name</label>
                  <input className="soft-input" value={editExt.vendor_name || ""} onChange={(e) => setEditExt({ ...editExt, vendor_name: e.target.value })} />
                </div>
                <div>
                  <label className="block text-xs text-[#788195] mb-1">Bill Number</label>
                  <input className="soft-input" value={editExt.bill_number || ""} onChange={(e) => setEditExt({ ...editExt, bill_number: e.target.value })} />
                </div>
                <div>
                  <label className="block text-xs text-[#788195] mb-1">Receipt Date</label>
                  <input type="date" className="soft-input" value={editExt.receipt_date || ""} onChange={(e) => setEditExt({ ...editExt, receipt_date: e.target.value })} />
                </div>
                <div>
                  <label className="block text-xs text-[#788195] mb-1">Total Amount (₹)</label>
                  <input type="number" step="0.01" className="soft-input" value={editExt.total_amount ?? ""} onChange={(e) => setEditExt({ ...editExt, total_amount: e.target.value })} />
                </div>
                <div>
                  <label className="block text-xs text-[#788195] mb-1">Amount Before GST (₹)</label>
                  <input type="number" step="0.01" className="soft-input" value={editExt.amount_before_gst ?? ""} onChange={(e) => setEditExt({ ...editExt, amount_before_gst: e.target.value })} />
                </div>
                <div>
                  <label className="block text-xs text-[#788195] mb-1">GST Amount (₹)</label>
                  <input type="number" step="0.01" className="soft-input" value={editExt.gst_amount ?? ""} onChange={(e) => setEditExt({ ...editExt, gst_amount: e.target.value })} />
                </div>
                <div>
                  <label className="block text-xs text-[#788195] mb-1">Company GSTIN</label>
                  <input className="soft-input" value={editExt.company_gstin || ""} onChange={(e) => setEditExt({ ...editExt, company_gstin: e.target.value })} />
                </div>
                <div>
                  <label className="block text-xs text-[#788195] mb-1">Employee Name on Bill</label>
                  <input className="soft-input" value={editExt.employee_name || ""} onChange={(e) => setEditExt({ ...editExt, employee_name: e.target.value })} />
                </div>
                <div>
                  <label className="block text-xs text-[#788195] mb-1">Prior Approval Ref</label>
                  <input className="soft-input" value={editExt.prior_approval_ref || ""} onChange={(e) => setEditExt({ ...editExt, prior_approval_ref: e.target.value })} />
                </div>
                <div>
                  <label className="block text-xs text-[#788195] mb-1">City</label>
                  <input className="soft-input" value={editExt.city || ""} onChange={(e) => setEditExt({ ...editExt, city: e.target.value })} />
                </div>
              </div>
            )}

            <Button loading={busy} onClick={handleSaveCorrection}>
              <Save className="h-4 w-4" />
              {t("audit.saveCorrection")}
            </Button>
          </div>
        </div>
      )}

      {/* Policy Audit Results & Line Items */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="soft-card p-5 space-y-3">
          <h2 className="text-sm font-semibold text-[#273044]">{t("audit.policyResults")}</h2>
          <div className="space-y-2.5">
            {(claim.latest_audit_run?.results || []).map((res) => (
              <div key={res.id} className="rounded-xl border border-[#E9EAF1] p-3 bg-[#F8FAFC] space-y-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-bold text-[#7776C7]">{res.policy_id}</span>
                  <Badge status={res.outcome} />
                </div>
                <p className="text-xs text-[#273044]">{res.explanation}</p>
                {res.required_action && (
                  <p className="text-[11px] font-medium text-[#D69A37]">Action: {res.required_action}</p>
                )}
              </div>
            ))}
          </div>
        </div>

        <div className="soft-card p-5 space-y-4">
          <h2 className="text-sm font-semibold text-[#273044]">Approvals & Finance Decision</h2>
          <div className="space-y-2 text-xs">
            <div className="flex items-center justify-between rounded-xl bg-[#F8FAFC] px-3 py-2.5 border border-[#E9EAF1]">
              <span>Manager Approval</span>
              <Badge status={claim.manager_approval_status} />
            </div>
            <div className="flex items-center justify-between rounded-xl bg-[#F8FAFC] px-3 py-2.5 border border-[#E9EAF1]">
              <span>Finance Head Approval (&gt;₹25k/mo)</span>
              <Badge status={claim.finance_head_approval_status} />
            </div>
          </div>

          <div className="flex flex-wrap gap-2 pt-2">
            {claim.manager_approval_status !== "Approved" && (
              <Button variant="secondary" loading={busy} onClick={() => handleAction(() => auditService.approve(claim.id, { approval_level: "manager" }), "Manager approval recorded.")}>
                <CheckCircle2 className="h-4 w-4" />
                {t("audit.approveManager")}
              </Button>
            )}
            {claim.finance_head_approval_status === "Pending" && (
              <Button variant="secondary" loading={busy} onClick={() => handleAction(() => auditService.approve(claim.id, { approval_level: "finance_head" }), "Finance Head approval recorded.")}>
                <CheckCircle2 className="h-4 w-4" />
                {t("audit.approveFinanceHead")}
              </Button>
            )}
            <Button variant="success" loading={busy} onClick={() => handleAction(() => auditService.approve(claim.id, { approval_level: "final" }), "Claim approved.")}>
              <CheckCircle2 className="h-4 w-4" />
              {t("audit.approveFinal")}
            </Button>
            <Button variant="danger" onClick={() => setRejectOpen(true)}>
              <XCircle className="h-4 w-4" />
              {t("audit.rejectClaim")}
            </Button>
            <Button variant="outline" onClick={() => setInfoOpen(true)}>
              <AlertTriangle className="h-4 w-4" />
              {t("audit.requestInfo")}
            </Button>
            <Button variant="outline" onClick={() => setNoteOpen(true)}>
              {t("audit.addNote")}
            </Button>
          </div>

          {claim.history?.length > 0 && (
            <div className="pt-3 border-t border-[#E9EAF1] space-y-1.5">
              <p className="text-xs font-semibold text-[#788195]">Audit Trail</p>
              <div className="max-h-36 overflow-y-auto space-y-1.5">
                {claim.history.map((h) => (
                  <div key={h.id} className="text-xs text-[#788195]">
                    <span className="font-semibold text-[#273044]">{h.action}</span> by {h.actor} — {h.details}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Reject Modal */}
      <Modal open={rejectOpen} onClose={() => setRejectOpen(false)} title={t("audit.rejectClaim")}>
        <div className="space-y-4">
          <textarea
            rows={3}
            className="soft-input"
            placeholder="Enter rejection reason (required)..."
            value={rejectReason}
            onChange={(e) => setRejectReason(e.target.value)}
          />
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setRejectOpen(false)}>Cancel</Button>
            <Button
              variant="danger"
              loading={busy}
              onClick={() =>
                handleAction(async () => {
                  await auditService.reject(claim.id, { reason: rejectReason });
                  setRejectOpen(false);
                  setRejectReason("");
                }, "Claim rejected.")
              }
            >
              Confirm Reject
            </Button>
          </div>
        </div>
      </Modal>

      {/* Request Info Modal */}
      <Modal open={infoOpen} onClose={() => setInfoOpen(false)} title={t("audit.requestInfo")}>
        <div className="space-y-4">
          <textarea
            rows={3}
            className="soft-input"
            placeholder="Describe missing information required from employee..."
            value={infoMsg}
            onChange={(e) => setInfoMsg(e.target.value)}
          />
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setInfoOpen(false)}>Cancel</Button>
            <Button
              loading={busy}
              onClick={() =>
                handleAction(async () => {
                  await auditService.requestInfo(claim.id, { message: infoMsg });
                  setInfoOpen(false);
                  setInfoMsg("");
                }, "Information requested.")
              }
            >
              Send Request
            </Button>
          </div>
        </div>
      </Modal>

      {/* Add Note Modal */}
      <Modal open={noteOpen} onClose={() => setNoteOpen(false)} title={t("audit.addNote")}>
        <div className="space-y-4">
          <textarea
            rows={3}
            className="soft-input"
            placeholder="Internal finance note..."
            value={noteMsg}
            onChange={(e) => setNoteMsg(e.target.value)}
          />
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setNoteOpen(false)}>Cancel</Button>
            <Button
              loading={busy}
              onClick={() =>
                handleAction(async () => {
                  await auditService.addNote(claim.id, { note: noteMsg });
                  setNoteOpen(false);
                  setNoteMsg("");
                }, "Note added.")
              }
            >
              Save Note
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
