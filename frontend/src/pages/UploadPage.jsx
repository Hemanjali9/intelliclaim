import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AlertCircle,
  AlertTriangle,
  Camera,
  CheckCircle2,
  FileText,
  Image as ImageIcon,
  RefreshCw,
  Sparkles,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { getReceiptFileUrl } from "../services/api";
import { claimsService } from "../services/claimsService";
import { receiptService } from "../services/receiptService";
import { useLanguage } from "../context/LanguageContext";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../components/common/Toast";
import Button from "../components/common/Button";

const CATEGORIES = ["Hotel", "Meals", "Client Meals", "Local Travel", "Intercity Travel", "Laundry", "Other"];

export default function UploadPage() {
  const { t } = useLanguage();
  const { user } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [employees, setEmployees] = useState([]);
  const [trips, setTrips] = useState([]);
  const [uploadedReceipts, setUploadedReceipts] = useState([]);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [extractingId, setExtractingId] = useState(null);
  const [langHint, setLangHint] = useState("auto");
  const [submitting, setSubmitting] = useState(false);
  const [pendingCapture, setPendingCapture] = useState(null);

  const [form, setForm] = useState({
    employee_id: "E001",
    vendor_name: "",
    bill_number: "",
    expense_date: "",
    city: "",
    category: "Meals",
    trip_project_code: "TR-101",
    trip_nights: "",
    business_purpose: "",
    employee_note: "",
    subtotal_before_gst: "",
    gst_amount: "",
    vendor_gstin: "",
    payment_method: "",
    claimed_amount: "",
  });

  useEffect(() => {
    claimsService
      .getMasterData()
      .then((data) => {
        setEmployees(data.employees || []);
        setTrips(data.trips_projects || []);
      })
      .catch((err) => showToast(err.message, "error"));
  }, [showToast]);

  const applyExtractionToForm = (ext) => {
    if (!ext) return;
    setForm((prev) => ({
      ...prev,
      vendor_name: ext.vendor_name || prev.vendor_name,
      bill_number: ext.bill_number || prev.bill_number,
      expense_date: ext.expense_date || ext.receipt_date || prev.expense_date,
      city: ext.city || prev.city,
      category: ext.expense_category || prev.category,
      trip_nights: ext.num_nights ? String(ext.num_nights) : prev.trip_nights,
      business_purpose: ext.business_purpose || prev.business_purpose,
      subtotal_before_gst:
        ext.subtotal_before_gst != null
          ? String(ext.subtotal_before_gst)
          : ext.amount_before_gst != null
          ? String(ext.amount_before_gst)
          : prev.subtotal_before_gst,
      gst_amount: ext.gst_amount != null ? String(ext.gst_amount) : prev.gst_amount,
      vendor_gstin: ext.vendor_gstin || ext.company_gstin || prev.vendor_gstin,
      payment_method: ext.payment_method || prev.payment_method,
      claimed_amount: ext.total_amount != null ? String(ext.total_amount) : prev.claimed_amount,
    }));
  };

  const handleFiles = async (fileList) => {
    const files = Array.from(fileList || []);
    if (!files.length) return;
    setUploading(true);
    setUploadProgress(0);
    try {
      const res = await receiptService.upload(files, setUploadProgress, {
        autoExtract: true,
        langHint,
        employeeNote: form.employee_note,
      });
      if (res.errors?.length) {
        res.errors.forEach((e) => showToast(`${e.filename}: ${e.error}`, "error"));
      }
      if (res.receipts?.length) {
        setUploadedReceipts((prev) => [...prev, ...res.receipts]);
        const completed = res.receipts.filter((r) => r.ocr_status === "Completed");
        if (completed.length > 0) {
          const latest = completed[completed.length - 1];
          applyExtractionToForm(latest.effective_extraction);
          showToast(
            `${completed.length} receipt(s) uploaded & extracted automatically.`,
            "success"
          );
        } else {
          showToast(
            `${res.receipts.length} receipt(s) uploaded. Extraction needs retry.`,
            "warning"
          );
        }
      }
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setUploading(false);
    }
  };

  const runExtraction = async (recId, forceOcr = false) => {
    setExtractingId(recId);
    try {
      const res = await receiptService.extract(recId, {
        lang_hint: langHint,
        employee_note: form.employee_note,
        translate: true,
        force_ocr: forceOcr,
      });
      const updated = res.receipt;
      setUploadedReceipts((prev) => prev.map((r) => (r.id === recId ? updated : r)));
      applyExtractionToForm(updated.effective_extraction);
      showToast("Receipt extraction completed & form updated.", "success");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setExtractingId(null);
    }
  };

  const removeReceipt = (id) => {
    setUploadedReceipts((prev) => prev.filter((r) => r.id !== id));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const lineItems = [];
      let sumTotal = 0;
      uploadedReceipts.forEach((rec) => {
        const ext = rec.effective_extraction;
        const amt = form.claimed_amount
          ? Number(form.claimed_amount)
          : ext?.total_amount ?? 0;
        if (amt > 0) {
          sumTotal += Number(amt);
          lineItems.push({
            receipt_id: rec.id,
            description: form.vendor_name || ext?.vendor_name || rec.original_filename,
            category: form.category || ext?.expense_category || "Other",
            quantity: 1,
            amount_before_gst:
              form.subtotal_before_gst !== ""
                ? Number(form.subtotal_before_gst)
                : ext?.subtotal_before_gst ?? ext?.amount_before_gst ?? amt,
            gst_amount:
              form.gst_amount !== "" ? Number(form.gst_amount) : ext?.gst_amount ?? 0,
            total_amount: amt,
            expense_date: form.expense_date || ext?.expense_date || ext?.receipt_date || null,
            city: form.city || ext?.city || null,
            has_receipt: true,
          });
        }
      });

      const payload = {
        employee_id: form.employee_id,
        expense_date: form.expense_date || null,
        city: form.city,
        category: form.category,
        trip_project_code: form.trip_project_code,
        trip_nights: form.trip_nights ? Number(form.trip_nights) : null,
        business_purpose: form.business_purpose,
        employee_note: form.employee_note,
        receipt_ids: uploadedReceipts.map((r) => r.id),
        line_items: lineItems,
        claimed_amount: sumTotal > 0 ? sumTotal : Number(form.claimed_amount || 0),
      };

      const res = await claimsService.create(payload);
      showToast(`Claim ${res.claim.claim_code} submitted & audited.`, "success");
      navigate(user?.role === "FINANCE_EXECUTIVE" ? `/finance/audit/${res.claim.id}` : "/employee/claims");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#273044]">{t("upload.title")}</h1>
        <p className="text-sm text-[#788195] mt-0.5">{t("upload.subtitle")}</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left: Dropzone & Uploaded Receipts */}
        <div className="lg:col-span-5 space-y-4">
          <div className="soft-card p-5 space-y-4">
            <div className="flex items-center justify-between">
              <label className="text-xs font-semibold text-[#788195]">{t("upload.langHint")}</label>
              <select
                value={langHint}
                onChange={(e) => setLangHint(e.target.value)}
                className="rounded-lg border border-[#E9EAF1] px-2.5 py-1 text-xs font-medium text-[#273044]"
              >
                <option value="auto">Auto / English</option>
                <option value="te">Telugu + English</option>
                <option value="hi">Hindi + English</option>
                <option value="ta">Tamil + English</option>
                <option value="kn">Kannada + English</option>
              </select>
            </div>

            <div
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                if (!uploading) handleFiles(e.dataTransfer.files);
              }}
              className="flex flex-col items-center justify-center border-2 border-dashed border-[#7776C7]/40 bg-[#F0EDFF]/30 rounded-2xl p-5 text-center space-y-3"
            >
              <UploadCloud className="h-9 w-9 text-[#7776C7]" />
              <div>
                <p className="text-sm font-semibold text-[#273044]">{t("upload.dropHere")}</p>
                <p className="text-xs text-[#788195] mt-0.5">
                  JPG, JPEG, PNG, PDF • Auto-extracts on upload
                </p>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 w-full pt-1">
                <label
                  className={`flex items-center justify-center gap-2 px-3.5 py-2.5 rounded-xl bg-white border border-[#E9EAF1] text-xs font-semibold text-[#273044] hover:border-[#7776C7] hover:text-[#7776C7] cursor-pointer transition min-h-[44px] ${
                    uploading ? "opacity-50 pointer-events-none" : ""
                  }`}
                >
                  <ImageIcon className="h-4 w-4 text-[#7776C7]" />
                  <span>Gallery / Files</span>
                  <input
                    type="file"
                    multiple
                    disabled={uploading}
                    accept="image/jpeg,image/png,image/jpg,application/pdf,.jpg,.jpeg,.png,.pdf"
                    className="hidden"
                    onChange={(e) => {
                      handleFiles(e.target.files);
                      e.target.value = "";
                    }}
                  />
                </label>
                <label
                  className={`flex items-center justify-center gap-2 px-3.5 py-2.5 rounded-xl bg-[#7776C7] text-white text-xs font-semibold hover:bg-[#6665b8] cursor-pointer transition min-h-[44px] ${
                    uploading ? "opacity-50 pointer-events-none" : ""
                  }`}
                >
                  <Camera className="h-4 w-4" />
                  <span>Capture Camera</span>
                  <input
                    type="file"
                    disabled={uploading}
                    accept="image/*"
                    capture="environment"
                    className="hidden"
                    onChange={(e) => {
                      const file = e.target.files?.[0];
                      if (file) {
                        const url = URL.createObjectURL(file);
                        setPendingCapture({ file, url });
                      }
                      e.target.value = "";
                    }}
                  />
                </label>
              </div>
            </div>

            {pendingCapture && (
              <div className="rounded-2xl border border-[#7776C7]/40 bg-white p-3 space-y-3 shadow-sm">
                <p className="text-xs font-semibold text-[#273044]">Preview captured receipt</p>
                <div className="rounded-xl overflow-hidden border border-[#E9EAF1] bg-[#F8FAFC] max-h-64 flex items-center justify-center">
                  <img
                    src={pendingCapture.url}
                    alt="Captured receipt preview"
                    className="max-h-64 object-contain"
                  />
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <button
                    type="button"
                    onClick={() => {
                      URL.revokeObjectURL(pendingCapture.url);
                      setPendingCapture(null);
                    }}
                    className="py-2.5 rounded-xl border border-[#E9EAF1] text-xs font-semibold text-[#788195] hover:bg-[#F8FAFC] min-h-[44px]"
                  >
                    Retake / Cancel
                  </button>
                  <button
                    type="button"
                    disabled={uploading}
                    onClick={() => {
                      const file = pendingCapture.file;
                      URL.revokeObjectURL(pendingCapture.url);
                      setPendingCapture(null);
                      handleFiles([file]);
                    }}
                    className="py-2.5 rounded-xl bg-[#7776C7] text-white text-xs font-semibold hover:bg-[#6665b8] disabled:opacity-60 min-h-[44px]"
                  >
                    Upload &amp; Extract
                  </button>
                </div>
              </div>
            )}

            {uploading && (
              <div className="space-y-1.5">
                <div className="flex items-center justify-between text-xs text-[#7776C7] font-medium">
                  <span className="flex items-center gap-1.5">
                    <Sparkles className="h-3.5 w-3.5 animate-pulse" />
                    {uploadProgress < 100
                      ? "Uploading receipt..."
                      : "Running OCR & AI extraction..."}
                  </span>
                  <span>{uploadProgress}%</span>
                </div>
                <div className="w-full bg-[#E9EAF1] rounded-full h-2 overflow-hidden">
                  <div className="bg-[#7776C7] h-2 transition-all" style={{ width: `${uploadProgress}%` }} />
                </div>
              </div>
            )}

            {/* Uploaded files list */}
            <div className="space-y-3">
              {uploadedReceipts.map((rec) => {
                const ext = rec.effective_extraction;
                const isImage = ["png", "jpg", "jpeg"].includes((rec.file_type || "").toLowerCase());
                return (
                  <div key={rec.id} className="rounded-xl border border-[#E9EAF1] p-3 bg-[#F8FAFC] space-y-2.5">
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-2 min-w-0">
                        <FileText className="h-4 w-4 text-[#7776C7] shrink-0" />
                        <div className="min-w-0">
                          <p className="text-xs font-semibold text-[#273044] truncate">{rec.original_filename}</p>
                          <p className="text-[11px] text-[#788195]">
                            {(rec.file_size / 1024).toFixed(1)} KB • {rec.ocr_status}
                            {rec.detected_language ? ` • ${rec.detected_language}` : ""}
                            {ext?.extraction_confidence != null
                              ? ` • ${Math.round(ext.extraction_confidence * 100)}% conf`
                              : ""}
                          </p>
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={() => removeReceipt(rec.id)}
                        className="text-[#788195] hover:text-[#D96868]"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>

                    {isImage && (
                      <div className="rounded-lg overflow-hidden border border-[#E9EAF1] bg-white max-h-48 flex items-center justify-center">
                        <img
                          src={getReceiptFileUrl(rec.id)}
                          alt={rec.original_filename}
                          className="max-h-48 object-contain"
                        />
                      </div>
                    )}

                    {rec.processing_error && (
                      <div className="flex items-start gap-1.5 text-xs text-[#D96868] bg-[#FCEEF3] rounded-lg p-2">
                        <AlertCircle className="h-3.5 w-3.5 shrink-0 mt-0.5" />
                        <span>{rec.processing_error}</span>
                      </div>
                    )}

                    {ext?.missing_fields?.length > 0 && (
                      <div className="flex items-start gap-1.5 text-[11px] text-[#B45309] bg-[#FFFBEB] rounded-lg p-2 border border-[#FDE68A]">
                        <AlertTriangle className="h-3.5 w-3.5 shrink-0 mt-0.5" />
                        <span>Missing field(s): {ext.missing_fields.join(", ")} — please verify on the right.</span>
                      </div>
                    )}

                    {ext?.warnings?.length > 0 && (
                      <div className="text-[11px] text-[#788195] space-y-0.5">
                        {ext.warnings.map((w, idx) => (
                          <p key={idx}>• {w}</p>
                        ))}
                      </div>
                    )}

                    <div className="flex items-center gap-2">
                      <Button
                        type="button"
                        variant={rec.ocr_status === "Completed" ? "outline" : "secondary"}
                        className="py-1.5 px-3 text-xs w-full"
                        loading={extractingId === rec.id}
                        onClick={() => runExtraction(rec.id, rec.ocr_status === "Failed")}
                      >
                        {rec.ocr_status === "Failed" ? (
                          <RefreshCw className="h-3.5 w-3.5" />
                        ) : (
                          <Sparkles className="h-3.5 w-3.5" />
                        )}
                        {rec.ocr_status === "Failed" ? t("upload.retryExtract") : "Re-extract"}
                      </Button>
                      {rec.ocr_status === "Completed" && (
                        <CheckCircle2 className="h-5 w-5 text-[#269B70] shrink-0" />
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        {/* Right: Auto-Populated Editable Claim Form */}
        <form onSubmit={handleSubmit} className="lg:col-span-7 soft-card p-5 sm:p-6 space-y-4">
          <div className="flex items-center justify-between gap-2 flex-wrap">
            <h2 className="text-base font-semibold text-[#273044]">{t("upload.claimDetails")}</h2>
            {uploadedReceipts.some((r) => r.ocr_status === "Completed") && (() => {
              const latestCompleted = [...uploadedReceipts].reverse().find((r) => r.ocr_status === "Completed");
              const src = latestCompleted?.effective_extraction?.extraction_source;
              if (src === "groq") {
                return (
                  <span className="text-[11px] font-medium px-2.5 py-1 rounded-full bg-[#E8F7F0] text-[#269B70]">
                    AI Extracted (Groq)
                  </span>
                );
              }
              return (
                <span className="text-[11px] font-medium px-2.5 py-1 rounded-full bg-[#FFFBEB] text-[#B45309] border border-[#FDE68A]">
                  Fallback Parser (Not AI)
                </span>
              );
            })()}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-[#788195] mb-1">{t("upload.employee")}</label>
              <select
                className="soft-input"
                value={form.employee_id}
                onChange={(e) => setForm({ ...form, employee_id: e.target.value })}
              >
                {employees.map((emp) => (
                  <option key={emp.employee_id} value={emp.employee_id}>
                    {emp.employee_id} — {emp.name} ({emp.department})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-medium text-[#788195] mb-1">Vendor / Merchant</label>
              <input
                type="text"
                className="soft-input"
                placeholder="Auto-extracted from receipt"
                value={form.vendor_name}
                onChange={(e) => setForm({ ...form, vendor_name: e.target.value })}
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-[#788195] mb-1">Bill / Invoice No.</label>
              <input
                type="text"
                className="soft-input"
                placeholder="Auto-extracted from receipt"
                value={form.bill_number}
                onChange={(e) => setForm({ ...form, bill_number: e.target.value })}
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-[#788195] mb-1">{t("upload.expenseDate")}</label>
              <input
                type="date"
                className="soft-input"
                value={form.expense_date}
                onChange={(e) => setForm({ ...form, expense_date: e.target.value })}
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-[#788195] mb-1">{t("upload.city")}</label>
              <input
                type="text"
                className="soft-input"
                placeholder="e.g. Hyderabad, Pune, Nagpur"
                value={form.city}
                onChange={(e) => setForm({ ...form, city: e.target.value })}
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-[#788195] mb-1">{t("upload.category")}</label>
              <select
                className="soft-input"
                value={form.category}
                onChange={(e) => setForm({ ...form, category: e.target.value })}
              >
                {CATEGORIES.map((cat) => (
                  <option key={cat} value={cat}>{cat}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-medium text-[#788195] mb-1">Subtotal Before GST (₹)</label>
              <input
                type="number"
                step="0.01"
                className="soft-input"
                placeholder="Auto-extracted"
                value={form.subtotal_before_gst}
                onChange={(e) => setForm({ ...form, subtotal_before_gst: e.target.value })}
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-[#788195] mb-1">GST Amount (₹)</label>
              <input
                type="number"
                step="0.01"
                className="soft-input"
                placeholder="Auto-extracted"
                value={form.gst_amount}
                onChange={(e) => setForm({ ...form, gst_amount: e.target.value })}
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-[#788195] mb-1">Total Claimed Amount (₹)</label>
              <input
                type="number"
                step="0.01"
                className="soft-input"
                placeholder="Auto-filled from receipt"
                value={form.claimed_amount}
                onChange={(e) => setForm({ ...form, claimed_amount: e.target.value })}
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-[#788195] mb-1">Vendor / Company GSTIN</label>
              <input
                type="text"
                className="soft-input"
                placeholder="Auto-extracted"
                value={form.vendor_gstin}
                onChange={(e) => setForm({ ...form, vendor_gstin: e.target.value })}
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-[#788195] mb-1">Payment Method</label>
              <input
                type="text"
                className="soft-input"
                placeholder="UPI, Card, Cash..."
                value={form.payment_method}
                onChange={(e) => setForm({ ...form, payment_method: e.target.value })}
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-[#788195] mb-1">{t("upload.tripProject")}</label>
              <select
                className="soft-input"
                value={form.trip_project_code}
                onChange={(e) => setForm({ ...form, trip_project_code: e.target.value })}
              >
                <option value="">-- Select or Leave Blank --</option>
                {trips.map((tr) => (
                  <option key={tr.code} value={tr.code}>
                    {tr.code} — {tr.name} ({tr.city})
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-[#788195] mb-1">{t("upload.tripNights")}</label>
              <input
                type="number"
                min="0"
                className="soft-input"
                placeholder="Optional (for Hotel / Laundry)"
                value={form.trip_nights}
                onChange={(e) => setForm({ ...form, trip_nights: e.target.value })}
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-[#788195] mb-1">{t("upload.businessPurpose")}</label>
              <input
                type="text"
                className="soft-input"
                placeholder="Client workshop, go-live support..."
                value={form.business_purpose}
                onChange={(e) => setForm({ ...form, business_purpose: e.target.value })}
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-[#788195] mb-1">{t("upload.employeeNote")}</label>
            <textarea
              rows={3}
              className="soft-input"
              placeholder="Employee note in English, Telugu (ఉదా: క్లయింట్ మీటింగ్ కోసం క్యాబ్), or Hindi..."
              value={form.employee_note}
              onChange={(e) => setForm({ ...form, employee_note: e.target.value })}
            />
          </div>

          <Button type="submit" loading={submitting} className="w-full sm:w-auto">
            {t("upload.submitClaim")}
          </Button>
        </form>
      </div>
    </div>
  );
}
