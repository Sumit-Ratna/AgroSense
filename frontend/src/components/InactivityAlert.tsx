"use client";

import { useState, useEffect } from "react";
import { AlertTriangle, X, Flame, ShieldAlert } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { BACKEND_URL } from "@/lib/backend";

export function InactivityAlert() {
  const [alertData, setAlertData] = useState<any>(null);
  const [isVisible, setIsVisible] = useState(false);

  useEffect(() => {
    // We simulate fetching the notification when the user first loads the app
    // In production, you would pull location and inactive_days from a user session
    async function checkInactivity() {
      try {
        const response = await fetch(`${BACKEND_URL}/advisory/inactivity-alert`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            location: "Ludhiana, Punjab",
            inactive_days: 5,
            weather_summary: {
              temperature_avg: 30.9,
              rainfall_total: 1.8,
              humidity_avg: 36.4
            }
          })
        });
        
        const data = await response.json();
        
        if (data.status === "success" && data.alert) {
          setAlertData(data.alert);
          setIsVisible(true);
        }
      } catch (err) {
        console.error("Failed to fetch inactivity alert", err);
      }
    }

    // Adding a slight delay to simulate "loading" and make the pop-up noticeable
    const timer = setTimeout(() => {
      checkInactivity();
    }, 1500);

    return () => clearTimeout(timer);
  }, []);

  if (!isVisible || !alertData) return null;

  const isHighUrgency = alertData.urgency === "High";

  return (
    <AnimatePresence>
      <motion.div
        initial={{ opacity: 0, y: 50, scale: 0.95 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        exit={{ opacity: 0, y: 50, scale: 0.95 }}
        transition={{ type: "spring", stiffness: 300, damping: 25 }}
        className={`fixed bottom-6 right-6 z-50 w-[360px] rounded-2xl border p-5 shadow-2xl backdrop-blur-2xl ${
          isHighUrgency 
            ? "border-red-500/30 bg-red-50/90 text-red-900" 
            : "border-amber-500/30 bg-amber-50/90 text-amber-900"
        }`}
      >
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-2">
            <span className={`flex size-8 shrink-0 items-center justify-center rounded-full ${isHighUrgency ? "bg-red-500/20" : "bg-amber-500/20"}`}>
                {isHighUrgency ? <ShieldAlert className="size-4 text-red-600" /> : <AlertTriangle className="size-4 text-amber-600" />}
            </span>
            <h4 className="font-bold">{alertData.notification_title}</h4>
          </div>
          <button 
            onClick={() => setIsVisible(false)}
            className="rounded-full p-1 opacity-60 transition hover:bg-black/5 hover:opacity-100"
          >
            <X className="size-4" />
          </button>
        </div>
        <p className="mt-3 text-sm font-medium leading-relaxed opacity-90">
          {alertData.notification_message}
        </p>
        <div className="mt-4 flex items-center justify-between border-t border-black/10 pt-3">
          <span className={`rounded-full px-2.5 py-1 text-[10px] font-bold uppercase tracking-wider ${
              isHighUrgency ? "bg-red-500/10 text-red-700" : "bg-amber-500/10 text-amber-700"
          }`}>
            Urgency: {alertData.urgency}
          </span>
          <button 
            onClick={() => setIsVisible(false)}
            className="text-xs font-bold underline decoration-transparent underline-offset-2 transition hover:decoration-current"
          >
            Dismiss
          </button>
        </div>
      </motion.div>
    </AnimatePresence>
  );
}
