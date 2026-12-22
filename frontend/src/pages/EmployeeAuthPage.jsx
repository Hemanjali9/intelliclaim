import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import {
  AlertCircle,
  ArrowLeft,
  Briefcase,
  CheckCircle2,
  Eye,
  EyeOff,
  Lock,
  User,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { authService } from "../services/authService";
import GoogleSignInButton from "../components/auth/GoogleSignInButton";

export default function EmployeeAuthPage() {
  const { loginEmployee, loginWithGoogle, authNotice, setAuthNotice } = useAuth();
  const navigate = useNavigate();

  const [tab, setTab] = useState("login"); // login | register
  const [showPw, setShowPw] = useState(false);
  const [remember, setRemember] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [loginForm, setLoginForm] = useState({ identifier: "", password: "" });
  const [regForm, setRegForm] = useState({
    full_name: "",
    employee_id: "",
    email: "",
    department: "Sales",
    designation: "Consultant",
    password: "",
    confirm_password: "",
  });

  const handleLogin = async (e) => {
    e.preventDefault();
    setError("");
    setSuccess("");
    setAuthNotice("");
    if (!loginForm.identifier.trim() || !loginForm.password) {
      setError("Please enter your email or Employee ID and password.");
      return;
    }
    setSubmitting(true);
    try {
      const res = await loginEmployee(loginForm.identifier.trim(), loginForm.password, remember);
      navigate(res.redirect_to || "/employee/dashboard", { replace: true });
    } catch (err) {
      setError(err.message || "Invalid employee credentials.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    setError("");
    setSuccess("");
    if (regForm.password !== regForm.confirm_password) {
      setError("Passwords do not match.");
      return;
    }
    setSubmitting(true);
    try {
      await authService.employeeRegister(regForm);
      setSuccess("Employee account created! You can now sign in.");
      setLoginForm({ identifier: regForm.email, password: "" });
      setTab("login");
    } catch (err) {
      setError(err.message || "Registration failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#F8FAFC] flex items-center justify-center px-4 py-8">
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full max-w-md"
      >
        <Link
          to="/"
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#788195] hover:text-[#273044] mb-4"
        >
          <ArrowLeft className="h-3.5 w-3.5" /> Back to Portal Selection
        </Link>

        <div className="bg-white rounded-3xl border border-[#E9EAF1] shadow-sm p-6 sm:p-8">
          <div className="flex items-center gap-3 mb-6">
            <div className="h-11 w-11 rounded-2xl bg-[#F0EDFF] text-[#7776C7] flex items-center justify-center">
              <Briefcase className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-[#273044]">Employee Portal</h1>
              <p className="text-xs text-[#788195]">Submit &amp; track your business expenses</p>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-1.5 p-1 bg-[#F8FAFC] rounded-xl border border-[#E9EAF1] mb-6">
            <button
              type="button"
              onClick={() => { setTab("login"); setError(""); }}
              className={`py-2 rounded-lg text-xs font-semibold transition min-h-[40px] ${
                tab === "login" ? "bg-white text-[#7776C7] shadow-sm" : "text-[#788195]"
              }`}
            >
              Employee Login
            </button>
            <button
              type="button"
              onClick={() => { setTab("register"); setError(""); setSuccess(""); }}
              className={`py-2 rounded-lg text-xs font-semibold transition min-h-[40px] ${
                tab === "register" ? "bg-white text-[#7776C7] shadow-sm" : "text-[#788195]"
              }`}
            >
              Create Account
            </button>
          </div>

          {(error || authNotice) && (
            <div className="mb-4 flex items-start gap-2 rounded-xl bg-red-50 border border-red-200 px-3.5 py-2.5 text-xs text-red-700">
              <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
              <span>{error || authNotice}</span>
            </div>
          )}
          {success && (
            <div className="mb-4 flex items-start gap-2 rounded-xl bg-emerald-50 border border-emerald-200 px-3.5 py-2.5 text-xs text-emerald-700">
              <CheckCircle2 className="h-4 w-4 shrink-0 mt-0.5" />
              <span>{success}</span>
            </div>
          )}

          {tab === "login" ? (
            <form onSubmit={handleLogin} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-[#273044] mb-1">
                  Employee Email or Employee ID
                </label>
                <div className="relative">
                  <User className="h-4 w-4 text-[#788195] absolute left-3.5 top-1/2 -translate-y-1/2" />
                  <input
                    type="text"
                    value={loginForm.identifier}
                    onChange={(e) => setLoginForm({ ...loginForm, identifier: e.target.value })}
                    placeholder="emp001@example.com or E001"
                    className="soft-input pl-10"
                    required
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs font-semibold text-[#273044] mb-1">Password</label>
                <div className="relative">
                  <Lock className="h-4 w-4 text-[#788195] absolute left-3.5 top-1/2 -translate-y-1/2" />
                  <input
                    type={showPw ? "text" : "password"}
                    value={loginForm.password}
                    onChange={(e) => setLoginForm({ ...loginForm, password: e.target.value })}
                    placeholder="Enter your password"
                    className="soft-input pl-10 pr-10"
                    required
                  />
                  <button
                    type="button"
                    onClick={() => setShowPw((v) => !v)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-[#788195]"
                    aria-label="Toggle password visibility"
                  >
                    {showPw ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>
              <label className="inline-flex items-center gap-2 text-xs text-[#788195] cursor-pointer">
                <input
                  type="checkbox"
                  checked={remember}
                  onChange={(e) => setRemember(e.target.checked)}
                  className="rounded border-[#E9EAF1] text-[#7776C7]"
                />
                Remember me
              </label>
              <button
                type="submit"
                disabled={submitting}
                className="w-full py-2.5 rounded-xl bg-[#7776C7] hover:bg-[#6665b8] disabled:opacity-60 text-white text-sm font-semibold min-h-[44px]"
              >
                {submitting ? "Signing in..." : "Login as Employee"}
              </button>
              <GoogleSignInButton
                disabled={submitting}
                onCredential={async (cred) => {
                  setError("");
                  setSubmitting(true);
                  try {
                    const res = await loginWithGoogle(cred, "EMPLOYEE", "", remember);
                    navigate(res.redirect_to || "/employee/dashboard", { replace: true });
                  } catch (err) {
                    setError(err.message || "Google sign-in failed.");
                  } finally {
                    setSubmitting(false);
                  }
                }}
              />
              <p className="text-center text-xs text-[#788195] pt-1">
                New employee?{" "}
                <button
                  type="button"
                  onClick={() => setTab("register")}
                  className="font-semibold text-[#7776C7] hover:underline"
                >
                  Create an employee account
                </button>
              </p>
            </form>
          ) : (
            <form onSubmit={handleRegister} className="space-y-3">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-[#273044] mb-1">Full Name</label>
                  <input
                    className="soft-input"
                    value={regForm.full_name}
                    onChange={(e) => setRegForm({ ...regForm, full_name: e.target.value })}
                    required
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-[#273044] mb-1">Employee ID</label>
                  <input
                    className="soft-input"
                    placeholder="E006"
                    value={regForm.employee_id}
                    onChange={(e) => setRegForm({ ...regForm, employee_id: e.target.value })}
                    required
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs font-semibold text-[#273044] mb-1">Official Email</label>
                <input
                  type="email"
                  className="soft-input"
                  value={regForm.email}
                  onChange={(e) => setRegForm({ ...regForm, email: e.target.value })}
                  required
                />
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-[#273044] mb-1">Department</label>
                  <input
                    className="soft-input"
                    value={regForm.department}
                    onChange={(e) => setRegForm({ ...regForm, department: e.target.value })}
                    required
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-[#273044] mb-1">Designation</label>
                  <input
                    className="soft-input"
                    value={regForm.designation}
                    onChange={(e) => setRegForm({ ...regForm, designation: e.target.value })}
                    required
                  />
                </div>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-[#273044] mb-1">Password</label>
                  <input
                    type="password"
                    className="soft-input"
                    value={regForm.password}
                    onChange={(e) => setRegForm({ ...regForm, password: e.target.value })}
                    required
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-[#273044] mb-1">Confirm Password</label>
                  <input
                    type="password"
                    className="soft-input"
                    value={regForm.confirm_password}
                    onChange={(e) => setRegForm({ ...regForm, confirm_password: e.target.value })}
                    required
                  />
                </div>
              </div>
              <p className="text-[11px] text-[#788195]">
                Minimum 8 chars with uppercase, lowercase, and a number. Role is strictly assigned as EMPLOYEE.
              </p>
              <button
                type="submit"
                disabled={submitting}
                className="w-full py-2.5 rounded-xl bg-[#7776C7] hover:bg-[#6665b8] disabled:opacity-60 text-white text-sm font-semibold min-h-[44px]"
              >
                {submitting ? "Creating Account..." : "Create Employee Account"}
              </button>
            </form>
          )}
        </div>
      </motion.div>
    </div>
  );
}
