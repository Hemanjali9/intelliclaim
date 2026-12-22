import React from "react";
import { FileSearch } from "lucide-react";

export default function EmptyState({ title = "No records found", description, action }) {
  return (
    <div className="soft-card flex flex-col items-center justify-center text-center py-12 px-6">
      <div className="h-12 w-12 rounded-2xl bg-[#F0EDFF] text-[#7776C7] flex items-center justify-center mb-3">
        <FileSearch className="h-6 w-6" />
      </div>
      <h3 className="text-base font-semibold text-[#273044]">{title}</h3>
      {description && <p className="mt-1 text-sm text-[#788195] max-w-md">{description}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}
