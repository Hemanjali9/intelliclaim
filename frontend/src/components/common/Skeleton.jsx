import React from "react";

export default function Skeleton({ className = "h-24 w-full" }) {
  return (
    <div className={`animate-pulse rounded-2xl bg-[#E9EAF1]/70 ${className}`} />
  );
}
