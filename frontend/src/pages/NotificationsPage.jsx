import React, { useEffect, useState } from "react";
import { Bell, CheckCheck, CheckCircle2, Info, AlertTriangle, XCircle } from "lucide-react";
import { notificationService } from "../services/authService";
import { useToast } from "../components/common/Toast";
import Skeleton from "../components/common/Skeleton";
import EmptyState from "../components/common/EmptyState";

const ICON_MAP = {
  success: { Icon: CheckCircle2, color: "text-emerald-600 bg-emerald-50" },
  warning: { Icon: AlertTriangle, color: "text-amber-600 bg-amber-50" },
  action_required: { Icon: AlertTriangle, color: "text-amber-600 bg-amber-50" },
  error: { Icon: XCircle, color: "text-red-600 bg-red-50" },
  info: { Icon: Info, color: "text-[#7776C7] bg-[#F0EDFF]" },
};

export default function NotificationsPage() {
  const { showToast } = useToast();
  const [items, setItems] = useState([]);
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [loading, setLoading] = useState(true);

  const load = () => {
    setLoading(true);
    notificationService
      .list(unreadOnly)
      .then((res) => setItems(res.notifications || []))
      .catch((err) => showToast(err.message, "error"))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [unreadOnly]);

  const handleMarkRead = async (id) => {
    try {
      await notificationService.markRead(id);
      setItems((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleMarkAll = async () => {
    try {
      await notificationService.markAllRead();
      setItems((prev) => prev.map((n) => ({ ...n, is_read: true })));
      showToast("All notifications marked as read.", "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-[#273044] flex items-center gap-2">
            <Bell className="h-6 w-6 text-[#7776C7]" />
            Notifications
          </h1>
          <p className="text-sm text-[#788195] mt-1">
            Real-time updates on claim submissions, reviews, approvals, and alerts.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setUnreadOnly((v) => !v)}
            className={`px-3.5 py-2 rounded-xl text-xs font-semibold border transition ${
              unreadOnly
                ? "bg-[#F0EDFF] border-[#7776C7]/40 text-[#7776C7]"
                : "bg-white border-[#E9EAF1] text-[#788195]"
            }`}
          >
            {unreadOnly ? "Showing Unread" : "Show All"}
          </button>
          <button
            onClick={handleMarkAll}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#7776C7] text-white text-xs font-semibold hover:bg-[#6665b8] transition"
          >
            <CheckCheck className="h-4 w-4" />
            Mark All Read
          </button>
        </div>
      </div>

      {loading ? (
        <Skeleton className="h-64" />
      ) : items.length === 0 ? (
        <EmptyState
          title="No notifications"
          description={unreadOnly ? "You have no unread notifications." : "Workflow updates will appear here."}
        />
      ) : (
        <div className="space-y-3">
          {items.map((n) => {
            const { Icon, color } = ICON_MAP[n.notification_type] || ICON_MAP.info;
            return (
              <div
                key={n.id}
                className={`bg-white rounded-2xl border p-4 flex items-start justify-between gap-4 transition ${
                  n.is_read ? "border-[#E9EAF1]" : "border-[#7776C7]/40 shadow-sm"
                }`}
              >
                <div className="flex items-start gap-3">
                  <div className={`h-9 w-9 rounded-xl flex items-center justify-center shrink-0 ${color}`}>
                    <Icon className="h-4 w-4" />
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <p className="text-sm font-semibold text-[#273044]">{n.title}</p>
                      {!n.is_read && <span className="h-2 w-2 rounded-full bg-[#7776C7]" />}
                    </div>
                    <p className="text-sm text-[#788195] mt-0.5">{n.message}</p>
                    <p className="text-[11px] text-[#788195] mt-1">
                      {n.created_at ? new Date(n.created_at).toLocaleString() : ""}
                    </p>
                  </div>
                </div>
                {!n.is_read && (
                  <button
                    onClick={() => handleMarkRead(n.id)}
                    className="text-xs font-semibold text-[#7776C7] hover:underline shrink-0"
                  >
                    Mark read
                  </button>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
