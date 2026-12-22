import React, { useEffect, useRef } from "react";

const GOOGLE_CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID || "";

export default function GoogleSignInButton({ onCredential, text = "continue_with", disabled = false }) {
  const containerRef = useRef(null);
  const callbackRef = useRef(onCredential);
  callbackRef.current = onCredential;

  useEffect(() => {
    if (!GOOGLE_CLIENT_ID || !containerRef.current) return;

    let cancelled = false;
    const renderBtn = () => {
      if (cancelled || !window.google?.accounts?.id || !containerRef.current) return false;
      window.google.accounts.id.initialize({
        client_id: GOOGLE_CLIENT_ID,
        callback: (response) => {
          if (response?.credential) {
            callbackRef.current(response.credential);
          }
        },
      });
      containerRef.current.innerHTML = "";
      window.google.accounts.id.renderButton(containerRef.current, {
        type: "standard",
        theme: "outline",
        size: "large",
        shape: "pill",
        text,
        width: Math.min(containerRef.current.offsetWidth || 320, 360),
      });
      return true;
    };

    if (!renderBtn()) {
      const interval = setInterval(() => {
        if (renderBtn()) clearInterval(interval);
      }, 250);
      return () => {
        cancelled = true;
        clearInterval(interval);
      };
    }
    return () => {
      cancelled = true;
    };
  }, [text]);

  if (!GOOGLE_CLIENT_ID) return null;

  return (
    <div className={`space-y-3 ${disabled ? "opacity-60 pointer-events-none" : ""}`}>
      <div className="relative flex items-center py-1">
        <div className="flex-grow border-t border-[#E9EAF1]" />
        <span className="shrink-0 mx-3 text-[11px] font-medium text-[#788195]">or</span>
        <div className="flex-grow border-t border-[#E9EAF1]" />
      </div>
      <div ref={containerRef} className="flex justify-center min-h-[44px]" />
    </div>
  );
}
