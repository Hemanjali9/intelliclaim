import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { clearStoredTokens, getStoredToken, setStoredTokens } from "../services/api";
import { authService } from "../services/authService";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [authNotice, setAuthNotice] = useState("");

  const logout = useCallback(async (notice = "") => {
    try {
      if (getStoredToken()) {
        await authService.logout();
      }
    } catch {
      // ignore network errors during logout
    } finally {
      clearStoredTokens();
      setUser(null);
      if (notice) setAuthNotice(notice);
    }
  }, []);

  const refreshUser = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return null;
    }
    try {
      const res = await authService.me();
      setUser(res.user);
      setAuthNotice("");
      return res.user;
    } catch {
      clearStoredTokens();
      setUser(null);
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  useEffect(() => {
    const handler = (ev) => {
      setUser(null);
      setAuthNotice(ev?.detail?.message || "Session expired. Please log in again.");
    };
    window.addEventListener("intelliclaim:unauthorized", handler);
    return () => window.removeEventListener("intelliclaim:unauthorized", handler);
  }, []);

  const _applyLogin = (res, remember) => {
    setStoredTokens(res.access_token, res.refresh_token, remember);
    setUser(res.user);
    setAuthNotice("");
    return res;
  };

  const login = async (email, password, remember = true) =>
    _applyLogin(await authService.login(email, password), remember);

  const loginEmployee = async (identifier, password, remember = true) =>
    _applyLogin(await authService.employeeLogin(identifier, password), remember);

  const loginManager = async (identifier, password, remember = true) =>
    _applyLogin(await authService.managerLogin(identifier, password), remember);

  const loginFinance = async (email, password, remember = true) =>
    _applyLogin(await authService.financeLogin(email, password), remember);

  const updateProfile = async (payload) => {
    const res = await authService.updateProfile(payload);
    setUser(res.user);
    return res;
  };

  const isFinance = user?.role === "FINANCE_EXECUTIVE";
  const isManager = user?.role === "MANAGER";
  const isEmployee = user?.role === "EMPLOYEE";
  const homePath = isFinance
    ? "/finance/dashboard"
    : isManager
    ? "/manager/dashboard"
    : "/employee/dashboard";

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        authNotice,
        setAuthNotice,
        isAuthenticated: Boolean(user),
        isFinance,
        isManager,
        isEmployee,
        homePath,
        login,
        loginEmployee,
        loginManager,
        loginFinance,
        logout,
        refreshUser,
        updateProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
