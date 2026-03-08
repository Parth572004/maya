export type Session = {
  id: string;
  source: string;
  service: string;
  stage: number;
  created_at: string;
  last_seen: string;
  is_active: boolean;
};

export type EventItem = {
  id: number;
  session_id: string;
  timestamp: string;
  service: string;
  command: string;
  behavior: string;
  decision: string;
  response: string;
  stage: number;
};

export type LiveEvent = {
  type: string;
  event_id: number;
  session_id: string;
  service: string;
  source: string;
  command: string;
  behavior: string;
  decision: string;
  response: string;
  stage: number;
  risk_score: number;
  confidence: number;
  recommended_action: string;
  timestamp: string;
};

export type InteractionResult = {
  session_id: string;
  behavior: string;
  stage: number;
  decision: string;
  response: string;
  risk_score: number;
  confidence: number;
  recommended_action: string;
};

export type SessionSummary = {
  session: Session;
  total_events: number;
  behaviors: Record<string, number>;
  latest_command: string | null;
  high_risk_events: number;
};

export type MetricsOverview = {
  total_sessions: number;
  active_sessions: number;
  total_events: number;
  high_risk_sessions: number;
  stage_distribution: Record<number, number>;
  behavior_distribution: Record<string, number>;
  top_commands: string[];
};
