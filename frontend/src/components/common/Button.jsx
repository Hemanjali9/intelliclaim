import React from "react";
import { motion } from "framer-motion";

const VARIANTS = {
  primary: "bg-[#7776C7] hover:bg-[#6564B8] text-white shadow-sm",
  secondary: "bg-[#F0EDFF] hover:bg-[#E4DFFE] text-[#7776C7]",
  teal: "bg-[#69A9A2] hover:bg-[#58968F] text-white shadow-sm",
  outline: "bg-white hover:bg-[#F8FAFC] text-[#273044] border border-[#E9EAF1]",
  danger: "bg-[#FCEEF3] hover:bg-[#F9DDE7] text-[#D96868] border border-[#F6CEDB]",
  success: "bg-[#E8F7F0] hover:bg-[#D4EFE2] text-[#269B70] border border-[#BCEAD5]",
};

export default function Button({
  children,
  variant = "primary",
  className = "",
  disabled = false,
  loading = false,
  type = "button",
  onClick,
  ...props
}) {
  return (
    <motion.button
      whileHover={disabled || loading ? undefined : { scale: 1.01 }}
      whileTap={disabled || loading ? undefined : { scale: 0.99 }}
      type={type}
      disabled={disabled || loading}
      onClick={onClick}
      className={`inline-flex items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-medium transition disabled:opacity-50 disabled:cursor-not-allowed ${VARIANTS[variant] || VARIANTS.primary} ${className}`}
      {...props}
    >
      {loading && (
        <span className="h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent" />
      )}
      {children}
    </motion.button>
  );
}
