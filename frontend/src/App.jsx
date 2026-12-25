import React, { Suspense, lazy } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { MotionConfig } from "framer-motion";
import { LanguageProvider } from "./context/LanguageContext";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { ToastProvider } from "./components/common/Toast";
import ProtectedRoute from "./components/auth/ProtectedRoute";
import RoleBasedRoute from "./components/auth/RoleBasedRoute";
import AppLayout from "./components/layout/AppLayout";
import Skeleton from "./components/common/Skeleton";

const RoleSelectionPage = lazy(() => import("./pages/RoleSelectionPage"));
const EmployeeAuthPage = lazy(() => import("./pages/EmployeeAuthPage"));
const ManagerAuthPage = lazy(() => import("./pages/ManagerAuthPage"));
const ManagerDashboardPage = lazy(() => import("./pages/ManagerDashboardPage"));
const ManagerClaimReviewPage = lazy(() => import("./pages/ManagerClaimReviewPage"));
const FinanceAuthPage = lazy(() => import("./pages/FinanceAuthPage"));
const LoginPage = lazy(() => import("./pages/LoginPage"));
const EmployeeDashboardPage = lazy(() => import("./pages/EmployeeDashboardPage"));
const DashboardPage = lazy(() => import("./pages/DashboardPage"));
const UploadPage = lazy(() => import("./pages/UploadPage"));
const ClaimsPage = lazy(() => import("./pages/ClaimsPage"));
const AuditPage = lazy(() => import("./pages/AuditPage"));
const PoliciesPage = lazy(() => import("./pages/PoliciesPage"));
const ReportsPage = lazy(() => import("./pages/ReportsPage"));
const SettingsPage = lazy(() => import("./pages/SettingsPage"));
const NotificationsPage = lazy(() => import("./pages/NotificationsPage"));
const ProfilePage = lazy(() => import("./pages/ProfilePage"));
const DuplicateAlertsPage = lazy(() => import("./pages/DuplicateAlertsPage"));
const AccessDeniedPage = lazy(() => import("./pages/AccessDeniedPage"));

function RootRoute() {
  const { isAuthenticated, loading, homePath } = useAuth();
  if (loading) return <Skeleton className="h-96 m-8" />;
  return isAuthenticated ? <Navigate to={homePath} replace /> : <RoleSelectionPage />;
}

function AuthenticatedShell({ allowedRoles, children }) {
  return (
    <ProtectedRoute>
      <RoleBasedRoute allowedRoles={allowedRoles}>
        <AppLayout>
          <Suspense fallback={<Skeleton className="h-96" />}>{children}</Suspense>
        </AppLayout>
      </RoleBasedRoute>
    </ProtectedRoute>
  );
}

export default function App() {
  return (
    <MotionConfig reducedMotion="user">
      <LanguageProvider>
        <AuthProvider>
          <ToastProvider>
            <BrowserRouter>
              <Suspense fallback={<Skeleton className="h-96 m-8" />}>
                <Routes>
                  <Route path="/" element={<RootRoute />} />
                  <Route path="/employee/auth" element={<EmployeeAuthPage />} />
                  <Route path="/manager/auth" element={<ManagerAuthPage />} />
                  <Route path="/finance/auth" element={<FinanceAuthPage />} />
                  <Route path="/login" element={<Navigate to="/" replace />} />
                  <Route
                    path="/unauthorized"
                    element={
                      <ProtectedRoute>
                        <AppLayout>
                          <AccessDeniedPage />
                        </AppLayout>
                      </ProtectedRoute>
                    }
                  />

                  {/* Employee Routes */}
                  <Route
                    path="/employee/dashboard"
                    element={
                      <AuthenticatedShell allowedRoles={["EMPLOYEE", "FINANCE_EXECUTIVE"]}>
                        <EmployeeDashboardPage />
                      </AuthenticatedShell>
                    }
                  />
                  <Route
                    path="/employee/claims/new"
                    element={
                      <AuthenticatedShell allowedRoles={["EMPLOYEE", "FINANCE_EXECUTIVE"]}>
                        <UploadPage />
                      </AuthenticatedShell>
                    }
                  />
                  <Route
                    path="/employee/claims"
                    element={
                      <AuthenticatedShell allowedRoles={["EMPLOYEE", "FINANCE_EXECUTIVE"]}>
                        <ClaimsPage />
                      </AuthenticatedShell>
                    }
                  />
                  <Route
                    path="/employee/history"
                    element={
                      <AuthenticatedShell allowedRoles={["EMPLOYEE", "FINANCE_EXECUTIVE"]}>
                        <ClaimsPage />
                      </AuthenticatedShell>
                    }
                  />
                  <Route
                    path="/employee/notifications"
                    element={
                      <AuthenticatedShell allowedRoles={["EMPLOYEE", "FINANCE_EXECUTIVE"]}>
                        <NotificationsPage />
                      </AuthenticatedShell>
                    }
                  />
                  <Route
                    path="/employee/profile"
                    element={
                      <AuthenticatedShell allowedRoles={["EMPLOYEE", "FINANCE_EXECUTIVE"]}>
                        <ProfilePage />
                      </AuthenticatedShell>
                    }
                  />

                  {/* Manager Routes */}
                  <Route
                    path="/manager/dashboard"
                    element={
                      <AuthenticatedShell allowedRoles={["MANAGER", "FINANCE_EXECUTIVE"]}>
                        <ManagerDashboardPage />
                      </AuthenticatedShell>
                    }
                  />
                  <Route
                    path="/manager/claims"
                    element={
                      <AuthenticatedShell allowedRoles={["MANAGER", "FINANCE_EXECUTIVE"]}>
                        <ManagerDashboardPage />
                      </AuthenticatedShell>
                    }
                  />
                  <Route
                    path="/manager/claims/:claimId"
                    element={
                      <AuthenticatedShell allowedRoles={["MANAGER", "FINANCE_EXECUTIVE"]}>
                        <ManagerClaimReviewPage />
                      </AuthenticatedShell>
                    }
                  />
                  <Route
                    path="/manager/notifications"
                    element={
                      <AuthenticatedShell allowedRoles={["MANAGER", "FINANCE_EXECUTIVE"]}>
                        <NotificationsPage />
                      </AuthenticatedShell>
                    }
                  />
                  <Route
                    path="/manager/profile"
                    element={
                      <AuthenticatedShell allowedRoles={["MANAGER", "FINANCE_EXECUTIVE"]}>
                        <ProfilePage />
                      </AuthenticatedShell>
                    }
                  />

                  {/* Finance Executive Routes */}
                  <Route
                    path="/finance/dashboard"
                    element={
                      <AuthenticatedShell allowedRoles={["FINANCE_EXECUTIVE"]}>
                        <DashboardPage />
                      </AuthenticatedShell>
                    }
                  />
                  <Route
                    path="/finance/pending"
                    element={
                      <AuthenticatedShell allowedRoles={["FINANCE_EXECUTIVE"]}>
                        <ClaimsPage />
                      </AuthenticatedShell>
                    }
                  />
                  <Route
                    path="/finance/claims"
                    element={
                      <AuthenticatedShell allowedRoles={["FINANCE_EXECUTIVE"]}>
                        <ClaimsPage />
                      </AuthenticatedShell>
                    }
                  />
                  <Route
                    path="/finance/audit"
                    element={
                      <AuthenticatedShell allowedRoles={["FINANCE_EXECUTIVE"]}>
                        <AuditPage />
                      </AuthenticatedShell>
                    }
                  />
                  <Route
                    path="/finance/audit/:claimId"
                    element={
                      <AuthenticatedShell allowedRoles={["FINANCE_EXECUTIVE"]}>
                        <AuditPage />
                      </AuthenticatedShell>
                    }
                  />
                  <Route
                    path="/finance/duplicates"
                    element={
                      <AuthenticatedShell allowedRoles={["FINANCE_EXECUTIVE"]}>
                        <DuplicateAlertsPage />
                      </AuthenticatedShell>
                    }
                  />
                  <Route
                    path="/finance/policies"
                    element={
                      <AuthenticatedShell allowedRoles={["FINANCE_EXECUTIVE"]}>
                        <PoliciesPage />
                      </AuthenticatedShell>
                    }
                  />
                  <Route
                    path="/finance/reports"
                    element={
                      <AuthenticatedShell allowedRoles={["FINANCE_EXECUTIVE"]}>
                        <ReportsPage />
                      </AuthenticatedShell>
                    }
                  />
                  <Route
                    path="/finance/notifications"
                    element={
                      <AuthenticatedShell allowedRoles={["FINANCE_EXECUTIVE"]}>
                        <NotificationsPage />
                      </AuthenticatedShell>
                    }
                  />
                  <Route
                    path="/finance/settings"
                    element={
                      <AuthenticatedShell allowedRoles={["FINANCE_EXECUTIVE"]}>
                        <SettingsPage />
                      </AuthenticatedShell>
                    }
                  />
                  <Route
                    path="/finance/profile"
                    element={
                      <AuthenticatedShell allowedRoles={["FINANCE_EXECUTIVE"]}>
                        <ProfilePage />
                      </AuthenticatedShell>
                    }
                  />

                  {/* Backward-compatible route redirects */}
                  <Route path="/upload" element={<Navigate to="/employee/claims/new" replace />} />
                  <Route path="/claims" element={<Navigate to="/employee/claims" replace />} />
                  <Route path="/audit" element={<Navigate to="/finance/audit" replace />} />
                  <Route path="/policies" element={<Navigate to="/finance/policies" replace />} />
                  <Route path="/reports" element={<Navigate to="/finance/reports" replace />} />
                  <Route path="/settings" element={<Navigate to="/finance/settings" replace />} />
                  <Route path="*" element={<RootRoute />} />
                </Routes>
              </Suspense>
            </BrowserRouter>
          </ToastProvider>
        </AuthProvider>
      </LanguageProvider>
    </MotionConfig>
  );
}
