import React, { useEffect, useRef, useState } from "react";

const GOOGLE_CLIENT_ID = (import.meta.env.VITE_GOOGLE_CLIENT_ID || "").trim();
let initializedForClientId = null;

export default function GoogleSignInButton({
  onCredential,
  onError,
  text = "continue_with",
  disabled = false,
}) {
  const containerRef = useRef(null);
  const callbackRef = useRef(onCredential);
  const errorRef = useRef(onError);
  callbackRef.current = onCredential;
  errorRef.current = onError;

  const [loadError, setLoadError] = useState("");

  useEffect(() => {
    if (!GOOGLE_CLIENT_ID || !containerRef.current) return;

    let cancelled = false;
    let attempts = 0;
    const MAX_ATTEMPTS = 24; // ~6s timeout

    const renderBtn = () => {
      if (cancelled || !window.google?.accounts?.id || !containerRef.current) return false;
      try {
        if (initializedForClientId !== GOOGLE_CLIENT_ID) {
          window.google.accounts.id.initialize({
            client_id: GOOGLE_CLIENT_ID,
            callback: (response) => {
              if (response?.credential) {
                callbackRef.current?.(response.credential);
              } else {
                errorRef.current?.("Google did not return a valid sign-in credential. Please retry.");
              }
            },
            auto_select: false,
            cancel_on_tap_outside: true,
          });
          initializedForClientId = GOOGLE_CLIENT_ID;
        }
        containerRef.current.innerHTML = "";
        window.google.accounts.id.renderButton(containerRef.current, {
          type: "standard",
          theme: "outline",
          size: "large",
          shape: "pill",
          text,
          width: Math.min(containerRef.current.offsetWidth || 320, 360),
        });
        setLoadError("");
        return true;
      } catch {
        const msg = "Unable to initialize Google Sign-In. Check Authorized JavaScript origins in Google Cloud Console.";
        setLoadError(msg);
        errorRef.current?.(msg);
        return true;
      }
    };

    if (!renderBtn()) {
      const interval = setInterval(() => {
        attempts += 1;
        if (renderBtn()) {
          clearInterval(interval);
        } else if (attempts >= MAX_ATTEMPTS) {
          clearInterval(interval);
          if (!cancelled) {
            const msg = "Google Sign-In could not load. Check your internet connection or ad-blocker and use email/password login.";
            setLoadError(msg);
          }
        }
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

  if (!GOOGLE_CLIENT_ID) {
    return (
      <p className="text-center text-[11px] text-[#788195] pt-1">
        Google Sign-In is disabled (missing <code>VITE_GOOGLE_CLIENT_ID</code>).
      </p>
    );
  }

  return (
    <div className={`space-y-3 ${disabled ? "opacity-60 pointer-events-none" : ""}`}>
      <div className="relative flex items-center py-1">
        <div className="flex-grow border-t border-[#E9EAF1]" />
        <span className="shrink-0 mx-3 text-[11px] font-medium text-[#788195]">or</span>
        <div className="flex-grow border-t border-[#E9EAF1]" />
      </div>
      {loadError ? (
        <p className="text-center text-[11px] text-amber-700 bg-amber-50 border border-amber-200 rounded-xl px-3 py-2">
          {loadError}
        </p>
      ) : (
        <div ref={containerRef} className="flex justify-center min-h-[44px]" />
      )}
    </div>
  );
}
