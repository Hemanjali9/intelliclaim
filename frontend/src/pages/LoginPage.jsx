import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { Eye, EyeOff, Lock, Mail, Sparkles, AlertCircle, ShieldCheck } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export default function LoginPage() {
  const { login, authNotice, setAuthNotice } = useAuth();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [remember, setRemember] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setAuthNotice("");

    const trimmedEmail = email.trim();
    if (!trimmedEmail || !password) {
      setError("Please enter both your email address and password.");
      return;
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmedEmail)) {
      setError("Please enter a valid email address.");
      return;
    }

    setSubmitting(true);
    try {
      const res = await login(trimmedEmail, password, remember);
      navigate(res.redirect_to || "/employee/dashboard", { replace: true });
    } catch (err) {
      setError(err.message || "Invalid email or password.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#F8FAFC] flex items-center justify-center px-4 py-10">
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.25 }}
        className="w-full max-w-md"
      >
        <div className="bg-white rounded-3xl border border-[#E9EAF1] shadow-sm p-8">
          <div className="flex items-center gap-3 mb-6">
            <div className="h-11 w-11 rounded-2xl bg-[#7776C7] text-white flex items-center justify-center shadow-sm">
              <Sparkles className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-[#273044] tracking-tight">IntelliClaim AI</h1>
              <p className="text-xs text-[#788195]">Meridian Services · Expense Auditing Platform</p>
            </div>
          </div>

          <div className="mb-6">
            <h2 className="text-lg font-semibold text-[#273044]">Sign in to your account</h2>
            <p className="text-sm text-[#788195] mt-1">
              Your workspace is assigned automatically based on your verified role.
            </p>
          </div>

          {(error || authNotice) && (
            <div className="mb-5 flex items-start gap-2.5 rounded-xl bg-red-50 border border-red-200 px-3.5 py-3 text-sm text-red-700">
              <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
              <span>{error || authNotice}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4" noValidate>
            <div>
              <label className="block text-xs font-semibold text-[#273044] mb-1.5" htmlFor="login-email">
                Email address
              </label>
              <div className="relative">
                <Mail className="h-4 w-4 text-[#788195] absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  id="login-email"
                  type="email"
                  autoComplete="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@company.com"
                  className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-[#E9EAF1] bg-[#F8FAFC] text-sm text-[#273044] focus:outline-none focus:ring-2 focus:ring-[#7776C7]/30 focus:border-[#7776C7] transition"
                  required
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-[#273044] mb-1.5" htmlFor="login-password">
                Password
              </label>
              <div className="relative">
                <Lock className="h-4 w-4 text-[#788195] absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  id="login-password"
                  type={showPassword ? "text" : "password"}
                  autoComplete="current-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter your password"
                  className="w-full pl-10 pr-11 py-2.5 rounded-xl border border-[#E9EAF1] bg-[#F8FAFC] text-sm text-[#273044] focus:outline-none focus:ring-2 focus:ring-[#7776C7]/30 focus:border-[#7776C7] transition"
                  required
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((s) => !s)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-[#788195] hover:text-[#273044] transition"
                  aria-label={showPassword ? "Hide password" : "Show password"}
                >
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </div>

            <div className="flex items-center justify-between pt-1">
              <label className="inline-flex items-center gap-2 text-xs text-[#788195] cursor-pointer">
                <input
                  type="checkbox"
                  checked={remember}
                  onChange={(e) => setRemember(e.target.checked)}
                  className="rounded border-[#E9EAF1] text-[#7776C7] focus:ring-[#7776C7]/30"
                />
                Keep me signed in
              </label>
              <span className="text-xs text-[#788195]">Role verified by server</span>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full py-2.5 px-4 rounded-xl bg-[#7776C7] hover:bg-[#6665b8] disabled:opacity-60 text-white text-sm font-semibold shadow-sm transition flex items-center justify-center gap-2"
            >
              {submitting ? "Signing in..." : "Sign In"}
            </button>
          </form>

          <div className="mt-6 pt-5 border-t border-[#E9EAF1] flex items-center gap-2 text-xs text-[#788195]">
            <ShieldCheck className="h-4 w-4 text-emerald-600 shrink-0" />
            <span>Protected by role-based JWT authentication and server-side RBAC.</span>
          </div>
        </div>
      </motion.div>
    </div>
  );
}
