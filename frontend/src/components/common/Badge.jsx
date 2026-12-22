import React from "react";
import { useLanguage } from "../../context/LanguageContext";

const STYLE_MAP = {
  "Within Policy": "bg-[#E8F7F0] text-[#269B70] border-[#BCEAD5]",
  Approved: "bg-[#E8F7F0] text-[#269B70] border-[#BCEAD5]",
  "Over Limit": "bg-[#FFF1E8] text-[#D69A37] border-[#F8D8BF]",
  "Needs Info": "bg-[#EAF3FF] text-[#3B6FD8] border-[#C9DDFB]",
  "Info Requested": "bg-[#EAF3FF] text-[#3B6FD8] border-[#C9DDFB]",
  Pending: "bg-[#F0EDFF] text-[#7776C7] border-[#DDD8FE]",
  "Possible Duplicate": "bg-[#FCEEF3] text-[#D96868] border-[#F6CEDB]",
  "Not Reimbursable": "bg-[#FCEEF3] text-[#D96868] border-[#F6CEDB]",
  Rejected: "bg-[#FCEEF3] text-[#D96868] border-[#F6CEDB]",
};

export default function Badge({ status, className = "" }) {
  const { tStatus } = useLanguage();
  const style = STYLE_MAP[status] || "bg-[#F8FAFC] text-[#788195] border-[#E9EAF1]";
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border whitespace-nowrap ${style} ${className}`}
    >
      {tStatus(status)}
    </span>
  );
}
