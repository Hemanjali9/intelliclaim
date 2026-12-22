import React, { useCallback, useEffect, useState } from "react";
import { Edit3, History, Plus, RefreshCw, RotateCcw } from "lucide-react";
import { policyService } from "../services/policyService";
import { useLanguage } from "../context/LanguageContext";
import { useToast } from "../components/common/Toast";
import Button from "../components/common/Button";
import Modal from "../components/common/Modal";
import Skeleton from "../components/common/Skeleton";

export default function PoliciesPage() {
  const { t } = useLanguage();
  const { showToast } = useToast();

  const [policies, setPolicies] = useState([]);
  const [versions, setVersions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  const [editing, setEditing] = useState(null);
  const [paramsText, setParamsText] = useState("");
  const [creatingOpen, setCreatingOpen] = useState(false);
  const [newRule, setNewRule] = useState({
    name: "",
    description: "",
    category: "Meals",
    rule_type: "amount_greater_than",
    threshold: "500",
    outcome: "Not Reimbursable",
  });

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [pRes, vRes] = await Promise.all([policyService.list(), policyService.versions()]);
      setPolicies(pRes.policies || []);
      setVersions(vRes.versions || []);
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const openEditor = (p) => {
    setEditing({ ...p });
    setParamsText(JSON.stringify(p.parameters || {}, null, 2));
  };

  const handleSavePolicy = async () => {
    setBusy(true);
    try {
      const parsedParams = JSON.parse(paramsText);
      await policyService.update(editing.policy_id, {
        name: editing.name,
        description: editing.description,
        is_active: editing.is_active,
        parameters: parsedParams,
        change_reason: "Edited via Policy Manager",
      });
      showToast(`Policy ${editing.policy_id} updated (new version saved).`, "success");
      setEditing(null);
      await loadData();
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setBusy(false);
    }
  };

  const handleCreateRule = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      await policyService.create({
        name: newRule.name,
        description: newRule.description,
        category: newRule.category,
        rule_type: newRule.rule_type,
        conditions: { category: newRule.category },
        parameters: { threshold: Number(newRule.threshold), outcome: newRule.outcome },
        is_active: true,
      });
      showToast("New dynamic policy rule created.", "success");
      setCreatingOpen(false);
      setNewRule({ name: "", description: "", category: "Meals", rule_type: "amount_greater_than", threshold: "500", outcome: "Not Reimbursable" });
      await loadData();
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setBusy(false);
    }
  };

  const handleReAuditAll = async () => {
    setBusy(true);
    try {
      const res = await policyService.reAuditAll();
      showToast(res.message, "success");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setBusy(false);
    }
  };

  const handleReset = async () => {
    setBusy(true);
    try {
      await policyService.resetDefaults();
      showToast("Restored Meridian Services default policies.", "success");
      await loadData();
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <Skeleton className="h-96" />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-[#273044]">{t("policies.title")}</h1>
          <p className="text-sm text-[#788195] mt-0.5">{t("policies.subtitle")}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button onClick={() => setCreatingOpen(true)}>
            <Plus className="h-4 w-4" />
            {t("policies.addRule")}
          </Button>
          <Button variant="teal" loading={busy} onClick={handleReAuditAll}>
            <RefreshCw className="h-4 w-4" />
            {t("policies.reAuditAll")}
          </Button>
          <Button variant="outline" loading={busy} onClick={handleReset}>
            <RotateCcw className="h-4 w-4" />
            {t("policies.restoreDefaults")}
          </Button>
        </div>
      </div>

      {/* Policies Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {policies.map((p) => (
          <div key={p.policy_id} className="soft-card p-5 flex flex-col justify-between gap-3">
            <div>
              <div className="flex items-center justify-between gap-2">
                <span className="inline-flex items-center px-2.5 py-0.5 rounded-lg bg-[#F0EDFF] text-[#7776C7] text-xs font-bold">
                  {p.policy_id} • v{p.version}
                </span>
                <span className={`text-xs font-semibold ${p.is_active ? "text-[#269B70]" : "text-[#788195]"}`}>
                  {p.is_active ? "Active" : "Disabled"}
                </span>
              </div>
              <h3 className="text-base font-semibold text-[#273044] mt-2">{p.name}</h3>
              <p className="text-xs text-[#788195] mt-1">{p.description}</p>
              <div className="mt-3 rounded-xl bg-[#F8FAFC] border border-[#E9EAF1] p-2.5 text-xs text-[#273044] font-mono">
                {JSON.stringify(p.parameters)}
              </div>
            </div>
            <div className="flex justify-end">
              <Button variant="outline" className="px-3 py-1.5 text-xs" onClick={() => openEditor(p)}>
                <Edit3 className="h-3.5 w-3.5" />
                Edit Rule
              </Button>
            </div>
          </div>
        ))}
      </div>

      {/* Version History */}
      <div className="soft-card p-5 space-y-3">
        <div className="flex items-center gap-2 text-sm font-semibold text-[#273044]">
          <History className="h-4 w-4 text-[#7776C7]" />
          <span>{t("policies.policyHistory")}</span>
        </div>
        <div className="max-h-56 overflow-y-auto divide-y divide-[#E9EAF1] text-xs">
          {versions.slice(0, 20).map((v) => (
            <div key={v.id} className="py-2 flex items-center justify-between gap-2">
              <div>
                <span className="font-bold text-[#7776C7]">{v.policy_id} v{v.version}</span>
                <span className="text-[#788195] ml-2">{v.change_reason}</span>
              </div>
              <span className="text-[#788195] shrink-0">{v.changed_by}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Edit Policy Modal */}
      <Modal open={Boolean(editing)} onClose={() => setEditing(null)} title={`Edit Policy ${editing?.policy_id}`}>
        {editing && (
          <div className="space-y-4">
            <div>
              <label className="block text-xs text-[#788195] mb-1">Policy Name</label>
              <input className="soft-input" value={editing.name} onChange={(e) => setEditing({ ...editing, name: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs text-[#788195] mb-1">Description</label>
              <textarea rows={2} className="soft-input" value={editing.description} onChange={(e) => setEditing({ ...editing, description: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs text-[#788195] mb-1">Parameters (JSON Limits)</label>
              <textarea rows={5} className="soft-input font-mono text-xs" value={paramsText} onChange={(e) => setParamsText(e.target.value)} />
            </div>
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" checked={editing.is_active} onChange={(e) => setEditing({ ...editing, is_active: e.target.checked })} />
              <span>Policy Active</span>
            </label>
            <div className="flex justify-end gap-2">
              <Button variant="outline" onClick={() => setEditing(null)}>{t("policies.cancel")}</Button>
              <Button loading={busy} onClick={handleSavePolicy}>{t("policies.saveChanges")}</Button>
            </div>
          </div>
        )}
      </Modal>

      {/* Add New Rule Modal */}
      <Modal open={creatingOpen} onClose={() => setCreatingOpen(false)} title={t("policies.addRule")}>
        <form onSubmit={handleCreateRule} className="space-y-4">
          <div>
            <label className="block text-xs text-[#788195] mb-1">Rule Name</label>
            <input required className="soft-input" placeholder="e.g. Entertainment Cap" value={newRule.name} onChange={(e) => setNewRule({ ...newRule, name: e.target.value })} />
          </div>
          <div>
            <label className="block text-xs text-[#788195] mb-1">Description</label>
            <textarea required rows={2} className="soft-input" placeholder="Explain when this rule triggers..." value={newRule.description} onChange={(e) => setNewRule({ ...newRule, description: e.target.value })} />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-[#788195] mb-1">Category</label>
              <select className="soft-input" value={newRule.category} onChange={(e) => setNewRule({ ...newRule, category: e.target.value })}>
                <option value="General">General (All)</option>
                <option value="Hotel">Hotel</option>
                <option value="Meals">Meals</option>
                <option value="Client Meals">Client Meals</option>
                <option value="Local Travel">Local Travel</option>
                <option value="Intercity Travel">Intercity Travel</option>
                <option value="Laundry">Laundry</option>
                <option value="Other">Other</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-[#788195] mb-1">Rule Type</label>
              <select className="soft-input" value={newRule.rule_type} onChange={(e) => setNewRule({ ...newRule, rule_type: e.target.value })}>
                <option value="amount_greater_than">Amount Greater Than</option>
                <option value="category_restriction">Category Restriction</option>
                <option value="monthly_employee_total">Monthly Employee Total</option>
                <option value="approval_requirement">Approval Requirement</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-[#788195] mb-1">Threshold (₹)</label>
              <input type="number" className="soft-input" value={newRule.threshold} onChange={(e) => setNewRule({ ...newRule, threshold: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs text-[#788195] mb-1">Outcome Action</label>
              <select className="soft-input" value={newRule.outcome} onChange={(e) => setNewRule({ ...newRule, outcome: e.target.value })}>
                <option value="Not Reimbursable">Not Reimbursable</option>
                <option value="Over Limit">Over Limit</option>
                <option value="Needs Info">Needs Info</option>
              </select>
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setCreatingOpen(false)}>{t("policies.cancel")}</Button>
            <Button type="submit" loading={busy}>Create Rule</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
