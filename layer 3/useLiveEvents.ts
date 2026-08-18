"use client";

import { useEffect, useRef, useState } from "react";
import { wsUrl } from "@/lib/api";
import type { LiveEvent } from "@/lib/types";

const MAX_EVENTS = 200;

export type ConnectionState = "connecting" | "open" | "closed" | "error";

/**
 * Subscribes to the Layer 2 event stream at /ws/events.
 * The frontend does not interpret or score events — it only
 * appends whatever the backend sends and renders it.
 */
export function useLiveEvents() {
  const [events, setEvents] = useState<LiveEvent[]>([]);
  const [state, setState] = useState<ConnectionState>("connecting");
  const socketRef = useRef<WebSocket | null>(null);
  const retryRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    let cancelled = false;

    function connect() {
      let url: string;
      try {
        url = wsUrl("/ws/events");
      } catch (e) {
        setState("error");
        return;
      }

      setState("connecting");
      const socket = new WebSocket(url);
      socketRef.current = socket;

      socket.onopen = () => {
        if (!cancelled) setState("open");
      };

      socket.onmessage = (msg) => {
        if (cancelled) return;
        try {
          const event: LiveEvent = JSON.parse(msg.data);
          setEvents((prev) => [event, ...prev].slice(0, MAX_EVENTS));
        } catch {
          // ignore malformed frames
        }
      };

      socket.onerror = () => {
        if (!cancelled) setState("error");
      };

      socket.onclose = () => {
        if (cancelled) return;
        setState("closed");
        retryRef.current = setTimeout(connect, 3000);
      };
    }

    connect();

    return () => {
      cancelled = true;
      if (retryRef.current) clearTimeout(retryRef.current);
      socketRef.current?.close();
    };
  }, []);

  return { events, state };
}
