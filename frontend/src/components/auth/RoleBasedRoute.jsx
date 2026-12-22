import React from "react";
import { useAuth } from "../../context/AuthContext";
import AccessDeniedPage from "../../pages/AccessDeniedPage";

export default function RoleBasedRoute({ allowedRoles, children }) {
  const { user } = useAuth();
  if (!user || !allowedRoles.includes(user.role)) {
    return <AccessDeniedPage />;
  }
  return children;
}
