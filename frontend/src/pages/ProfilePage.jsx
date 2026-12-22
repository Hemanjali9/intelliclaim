import React, { useState } from "react";
import { User, ShieldCheck, Save, Lock } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { authService } from "../services/authService";
import { useToast } from "../components/common/Toast";

export default function ProfilePage() {
  const { user, updateProfile } = useAuth();
  const { showToast } = useToast();

  const [form, setForm] = useState({
    full_name: user?.full_name || "",
    department: user?.department || "",
    designation: user?.designation || "",
  });
  const [saving, setSaving] = useState(false);

  const [pwForm, setPwForm] = useState({
    current_password: "",
    new_password: "",
    confirm_password: "",
  });
  const [pwSaving, setPwSaving] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await updateProfile(form);
      showToast("Profile updated successfully.", "success");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setSaving(false);
    }
  };

  const handlePasswordChange = async (e) => {
    e.preventDefault();
    if (pwForm.new_password !== pwForm.confirm_password) {
      showToast("New passwords do not match.", "error");
      return;
    }
    setPwSaving(true);
    try {
      await authService.changePassword(pwForm);
      setPwForm({ current_password: "", new_password: "", confirm_password: "" });
      showToast("Password changed successfully.", "success");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setPwSaving(false);
    }
  };

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#273044] flex items-center gap-2">
          <User className="h-6 w-6 text-[#7776C7]" />
          My Profile
        </h1>
        <p className="text-sm text-[#788195] mt-1">
          View your account details, update permitted profile fields, or change your password.
        </p>
      </div>

      <div className="bg-white rounded-2xl border border-[#E9EAF1] p-6 space-y-6">
        <div className="flex flex-wrap items-center gap-3 pb-4 border-b border-[#E9EAF1]">
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-[#F0EDFF] text-[#7776C7] text-xs font-semibold">
            <ShieldCheck className="h-3.5 w-3.5" />
            {user?.role}
          </div>
          {user?.employee_id && (
            <span className="text-xs font-medium text-[#788195]">Employee ID: {user.employee_id}</span>
          )}
          <span className="text-xs font-medium text-[#788195]">Email: {user?.email}</span>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-[#273044] mb-1.5">Full Name</label>
            <input
              type="text"
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              className="soft-input"
              required
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-[#273044] mb-1.5">Department</label>
              <input
                type="text"
                value={form.department}
                onChange={(e) => setForm({ ...form, department: e.target.value })}
                className="soft-input"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#273044] mb-1.5">Designation</label>
              <input
                type="text"
                value={form.designation}
                onChange={(e) => setForm({ ...form, designation: e.target.value })}
                className="soft-input"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#7776C7] hover:bg-[#6665b8] disabled:opacity-60 text-white text-sm font-semibold transition min-h-[44px]"
          >
            <Save className="h-4 w-4" />
            {saving ? "Saving..." : "Save Changes"}
          </button>
        </form>
      </div>

      <div className="bg-white rounded-2xl border border-[#E9EAF1] p-6 space-y-4">
        <h2 className="text-base font-bold text-[#273044] flex items-center gap-2">
          <Lock className="h-4 w-4 text-[#7776C7]" />
          Change Password
        </h2>
        <form onSubmit={handlePasswordChange} className="space-y-3">
          <div>
            <label className="block text-xs font-semibold text-[#273044] mb-1">Current Password</label>
            <input
              type="password"
              className="soft-input"
              value={pwForm.current_password}
              onChange={(e) => setPwForm({ ...pwForm, current_password: e.target.value })}
              required
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-[#273044] mb-1">New Password</label>
              <input
                type="password"
                className="soft-input"
                value={pwForm.new_password}
                onChange={(e) => setPwForm({ ...pwForm, new_password: e.target.value })}
                required
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#273044] mb-1">Confirm New Password</label>
              <input
                type="password"
                className="soft-input"
                value={pwForm.confirm_password}
                onChange={(e) => setPwForm({ ...pwForm, confirm_password: e.target.value })}
                required
              />
            </div>
          </div>
          <button
            type="submit"
            disabled={pwSaving}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#273044] hover:bg-[#1e2636] disabled:opacity-60 text-white text-sm font-semibold transition min-h-[44px]"
          >
            {pwSaving ? "Updating..." : "Update Password"}
          </button>
        </form>
      </div>
    </div>
  );
}
