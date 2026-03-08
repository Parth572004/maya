import type { EventItem, Session } from './types';

const BASE = 'http://localhost:8000';

export async function fetchSessions(): Promise<Session[]> {
  const res = await fetch(`${BASE}/api/v1/sessions`);
  if (!res.ok) throw new Error('Failed to fetch sessions');
  return res.json();
}

export async function fetchSessionEvents(sessionId: string): Promise<EventItem[]> {
  const res = await fetch(`${BASE}/api/v1/sessions/${sessionId}/events`);
  if (!res.ok) throw new Error('Failed to fetch session events');
  return res.json();
}

export function openLiveSocket(): WebSocket {
  return new WebSocket('ws://localhost:8000/ws/events');
}
