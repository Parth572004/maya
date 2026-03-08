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
  timestamp: string;
};
