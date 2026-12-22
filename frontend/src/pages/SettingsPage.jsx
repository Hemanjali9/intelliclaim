import React, { useEffect, useState } from "react";
import { reportService } from "../services/reportService";
import { useLanguage } from "../context/LanguageContext";
import { useToast } from "../components/common/Toast";
import Button from "../components/common/Button";

export default function SettingsPage() {
  const { lang, setLang, t } = useLanguage();
  const { showToast } = useToast();
  const [data, setData] = useState(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    reportService.getSettings().then(setData).catch(() => {});
  }, []);

  const savePrefs = async (nextLang) => {
    setSaving(true);
    try {
      setLang(nextLang);
      const res = await reportService.updateSettings({ interface_language: nextLang });
      setData((prev) => ({ ...prev, settings: res.settings }));
      showToast("Settings saved.", "success");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl font-bold text-[#273044]">{t("settings.title")}</h1>
        <p className="text-sm text-[#788195] mt-0.5">{t("settings.subtitle")}</p>
      </div>

      <div className="soft-card p-5 space-y-4">
        <h2 className="text-sm font-semibold text-[#273044]">{t("settings.interfaceLanguage")}</h2>
        <div className="flex flex-wrap gap-3">
          {[
            { code: "en", label: "English" },
            { code: "te", label: "తెలుగు (Telugu)" },
            { code: "hi", label: "हिन्दी (Hindi)" },
          ].map((opt) => (
            <Button
              key={opt.code}
              variant={lang === opt.code ? "primary" : "outline"}
              loading={saving && lang === opt.code}
              onClick={() => savePrefs(opt.code)}
            >
              {opt.label}
            </Button>
          ))}
        </div>
      </div>

      <div className="soft-card p-5 space-y-3">
        <h2 className="text-sm font-semibold text-[#273044]">{t("settings.systemHealth")}</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
          <div className="rounded-xl bg-[#F8FAFC] p-3 border border-[#E9EAF1]">
            <p className="text-xs text-[#788195]">Employees Loaded</p>
            <p className="font-bold text-[#273044]">{data?.stats?.employees_count ?? "-"}</p>
          </div>
          <div className="rounded-xl bg-[#F8FAFC] p-3 border border-[#E9EAF1]">
            <p className="text-xs text-[#788195]">Active Policies</p>
            <p className="font-bold text-[#273044]">{data?.stats?.active_policies_count ?? "-"}</p>
          </div>
          <div className="rounded-xl bg-[#F8FAFC] p-3 border border-[#E9EAF1]">
            <p className="text-xs text-[#788195]">Stored Claims / Receipts</p>
            <p className="font-bold text-[#273044]">
              {data?.stats?.claims_count ?? 0} claims / {data?.stats?.receipts_count ?? 0} receipts
            </p>
          </div>
          <div className="rounded-xl bg-[#F8FAFC] p-3 border border-[#E9EAF1]">
            <p className="text-xs text-[#788195]">Groq AI Status</p>
            <p className="font-bold text-[#273044]">
              {data?.stats?.groq_configured ? `Connected (${data.stats.groq_model})` : "Fallback Parser (Set GROQ_API_KEY in backend/.env)"}
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
