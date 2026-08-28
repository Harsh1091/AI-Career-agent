import { useEffect, useRef } from "react";
import { API_BASE } from "./api";

/**
 * Server-Sent Events hook for live workflow/dashboard updates.
 * Reconnects only when `active` changes; onData is kept in a ref so passing a
 * fresh inline callback each render does not tear down the connection.
 */
export function useStream(onData, active = true) {
  const cbRef = useRef(onData);
  cbRef.current = onData;

  useEffect(() => {
    if (!active) return;
    const token = localStorage.getItem("token");
    if (!token || typeof EventSource === "undefined") return;

    let es;
    let retry;
    const connect = () => {
      es = new EventSource(`${API_BASE}/v1/stream?token=${token}`);
      es.onmessage = (e) => {
        try {
          const data = JSON.parse(e.data);
          if (!data.error) cbRef.current?.(data);
        } catch {}
      };
      es.onerror = () => {
        es.close();
        retry = setTimeout(connect, 3000);
      };
    };
    connect();
    return () => { if (es) es.close(); if (retry) clearTimeout(retry); };
  }, [active]);
}
