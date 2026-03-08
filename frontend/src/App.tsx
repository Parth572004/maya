import { useEffect, useMemo, useRef, useState } from 'react';

import { fetchSessionEvents, fetchSessions, openLiveSocket } from './api';
import type { EventItem, LiveEvent, Session } from './types';

const stageNames = ['Foothold', 'Recon', 'Escalation', 'Lateral', 'Exfiltration'];

export default function App() {
  const [sessions, setSessions] = useState<Session[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [events, setEvents] = useState<EventItem[]>([]);
  const [status, setStatus] = useState<string>('connecting');
  const [replayIndex, setReplayIndex] = useState<number | null>(null);
  const replayTimer = useRef<number | null>(null);

  const selectedSession = useMemo(
    () => sessions.find((session) => session.id === selected) ?? null,
    [sessions, selected]
  );

  useEffect(() => {
    void refreshSessions();
  }, []);

  useEffect(() => {
    if (!selected) return;
    void refreshEvents(selected);
  }, [selected]);

  useEffect(() => {
    const socket = openLiveSocket();

    socket.onopen = () => setStatus('live');
    socket.onclose = () => setStatus('disconnected');
    socket.onerror = () => setStatus('error');

    socket.onmessage = (msg) => {
      const incoming: LiveEvent = JSON.parse(msg.data);
      void refreshSessions();
      if (incoming.session_id === selected) {
        setEvents((prev) => [
          ...prev,
          {
            id: incoming.event_id,
            session_id: incoming.session_id,
            timestamp: incoming.timestamp,
            service: incoming.service,
            command: incoming.command,
            behavior: incoming.behavior,
            decision: incoming.decision,
            response: incoming.response,
            stage: incoming.stage
          }
        ]);
      }
    };

    return () => socket.close();
  }, [selected]);

  function startReplay() {
    if (!events.length) return;
    if (replayTimer.current) window.clearInterval(replayTimer.current);
    setReplayIndex(0);
    replayTimer.current = window.setInterval(() => {
      setReplayIndex((current) => {
        if (current === null) return 0;
        if (current >= events.length - 1) {
          if (replayTimer.current) window.clearInterval(replayTimer.current);
          return current;
        }
        return current + 1;
      });
    }, 1000);
  }

  async function refreshSessions() {
    const data = await fetchSessions();
    setSessions(data);
    if (!selected && data.length) {
      setSelected(data[0].id);
    }
  }

  async function refreshEvents(sessionId: string) {
    const data = await fetchSessionEvents(sessionId);
    setEvents(data);
    setReplayIndex(null);
  }

  const visibleEvents = replayIndex === null ? events : events.slice(0, replayIndex + 1);

  return (
    <div className="layout">
      <header className="topbar">
        <h1>MAYA Operator Console</h1>
        <span className={`status status-${status}`}>stream: {status}</span>
      </header>

      <main className="grid">
        <section className="panel sessions">
          <h2>Active Sessions</h2>
          <div className="list">
            {sessions.map((session) => (
              <button
                key={session.id}
                className={`session-card ${selected === session.id ? 'selected' : ''}`}
                onClick={() => setSelected(session.id)}
              >
                <div className="row">
                  <strong>{session.source}</strong>
                  <span>Stage {session.stage}</span>
                </div>
                <div className="meta">{session.service} · {new Date(session.last_seen).toLocaleTimeString()}</div>
              </button>
            ))}
            {!sessions.length && <div className="empty">No sessions yet</div>}
          </div>
        </section>

        <section className="panel intel">
          <h2>Session Intelligence</h2>
          {selectedSession ? (
            <>
              <p><strong>Session:</strong> {selectedSession.id}</p>
              <p><strong>Source:</strong> {selectedSession.source}</p>
              <p><strong>Current Stage:</strong> {stageNames[selectedSession.stage] ?? `Stage ${selectedSession.stage}`}</p>
              <p><strong>Created:</strong> {new Date(selectedSession.created_at).toLocaleString()}</p>
              <div className="actions">
                <button onClick={startReplay}>Replay Session</button>
                <button onClick={() => void refreshEvents(selectedSession.id)}>Refresh History</button>
              </div>
            </>
          ) : (
            <div className="empty">Select a session</div>
          )}
        </section>

        <section className="panel timeline">
          <h2>Command Timeline</h2>
          <div className="timeline-list">
            {visibleEvents.map((event) => (
              <article key={event.id} className="event">
                <div className="row">
                  <code>{event.command}</code>
                  <span>{new Date(event.timestamp).toLocaleTimeString()}</span>
                </div>
                <div className="meta">behavior={event.behavior} · decision={event.decision} · stage={event.stage}</div>
                <pre>{event.response}</pre>
              </article>
            ))}
            {!visibleEvents.length && <div className="empty">No command events yet</div>}
          </div>
        </section>
      </main>
    </div>
  );
}
