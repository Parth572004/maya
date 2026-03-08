import type { EventItem, InteractionResult, MetricsOverview, Session, SessionSummary } from './types';

const BASE = 'http://localhost:8000';

export async function fetchSessions(filters?: {
  service?: string;
  minStage?: number;
  activeOnly?: boolean;
}): Promise<Session[]> {
  const params = new URLSearchParams();
  if (filters?.service) params.set('service', filters.service);
  if (typeof filters?.minStage === 'number') params.set('min_stage', String(filters.minStage));
  if (filters?.activeOnly) params.set('active_only', 'true');
  const url = `${BASE}/api/v1/sessions${params.toString() ? `?${params.toString()}` : ''}`;
  const res = await fetch(url);
  if (!res.ok) throw new Error('Failed to fetch sessions');
  return res.json();
}

export async function fetchSessionEvents(sessionId: string, behavior?: string): Promise<EventItem[]> {
  const params = new URLSearchParams();
  if (behavior) params.set('behavior', behavior);
  const url = `${BASE}/api/v1/sessions/${sessionId}/events${params.toString() ? `?${params.toString()}` : ''}`;
  const res = await fetch(url);
  if (!res.ok) throw new Error('Failed to fetch session events');
  return res.json();
}

export async function fetchSessionSummary(sessionId: string): Promise<SessionSummary> {
  const res = await fetch(`${BASE}/api/v1/sessions/${sessionId}/summary`);
  if (!res.ok) throw new Error('Failed to fetch session summary');
  return res.json();
}

export async function fetchMetricsOverview(): Promise<MetricsOverview> {
  const res = await fetch(`${BASE}/api/v1/metrics/overview`);
  if (!res.ok) throw new Error('Failed to fetch metrics overview');
  return res.json();
}

export async function postInteraction(payload: {
  source: string;
  service: string;
  command: string;
  session_hint?: string | null;
}): Promise<InteractionResult> {
  const res = await fetch(`${BASE}/api/v1/interactions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!res.ok) throw new Error('Failed to post interaction');
  return res.json();
}

export function openLiveSocket(): WebSocket {
  return new WebSocket('ws://localhost:8000/ws/events');
}
