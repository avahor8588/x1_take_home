import { useEffect, useMemo, useState } from "react";
import "./App.css";
import { apiRequest, buildLogWebSocketUrl } from "./api";
import type { Sandbox, SandboxEvent, SandboxPhase } from "./types";

const PHASES: SandboxPhase[] = [
  "provisioning",
  "ready",
  "stopped",
  "destroying",
  "destroyed",
  "error",
];

type LogLine = { text: string; ts: string };

function App() {
  const [apiKey, setApiKey] = useState(
    () => window.localStorage.getItem("sandbox.apiKey") ?? "",
  );
  const [apiKeyDraft, setApiKeyDraft] = useState(apiKey);
  const [sandboxes, setSandboxes] = useState<Sandbox[]>([]);
  const [phaseFilter, setPhaseFilter] = useState<SandboxPhase | "all">("all");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [events, setEvents] = useState<SandboxEvent[]>([]);
  const [logs, setLogs] = useState<LogLine[]>([]);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [actionBusy, setActionBusy] = useState(false);

  useEffect(() => {
    if (!apiKey) {
      setSandboxes([]);
      return;
    }
    let cancelled = false;
    const fetchSandboxes = async () => {
      try {
        const data = await apiRequest<Sandbox[]>("/sandboxes", { apiKey });
        if (!cancelled) {
          setSandboxes(data);
          if (!selectedId && data.length) {
            setSelectedId(data[0].id);
          }
        }
      } catch (err) {
        console.error(err);
        if (!cancelled) setStatusMessage((err as Error).message);
      }
    };
    fetchSandboxes();
    const interval = setInterval(fetchSandboxes, 5000);
    return () => {
      cancelled = true;
      clearInterval(interval);
    };
  }, [apiKey, selectedId]);

  useEffect(() => {
    if (!apiKey || !selectedId) {
      setEvents([]);
      setLogs([]);
      return;
    }
    let cancelled = false;
    const loadDetails = async () => {
      try {
        const [eventData, logData] = await Promise.all([
          apiRequest<SandboxEvent[]>(`/sandboxes/${selectedId}/events`, {
            apiKey,
          }),
          apiRequest<{ line: string; created_at: string }[]>(
            `/sandboxes/${selectedId}/logs`,
            { apiKey },
          ),
        ]);
        if (!cancelled) {
          setEvents(eventData);
          setLogs(
            logData.map((entry) => ({
              text: entry.line,
              ts: entry.created_at,
            })),
          );
        }
      } catch (err) {
        console.error(err);
      }
    };
    loadDetails();
    const ws = new WebSocket(`${buildLogWebSocketUrl(selectedId)}?token=${apiKey}`);
    ws.onmessage = (ev) => {
      setLogs((prev) => [
        ...prev.slice(-199),
        { text: ev.data as string, ts: new Date().toISOString() },
      ]);
    };
    ws.onerror = () => setStatusMessage("Log stream disconnected");
    return () => {
      cancelled = true;
      ws.close();
    };
  }, [apiKey, selectedId]);

  const filteredSandboxes = useMemo(() => {
    if (phaseFilter === "all") return sandboxes;
    return sandboxes.filter((sb) => sb.phase === phaseFilter);
  }, [sandboxes, phaseFilter]);

  const stats = useMemo(() => {
    return PHASES.reduce<Record<SandboxPhase, number>>((acc, phase) => {
      acc[phase] = sandboxes.filter((sb) => sb.phase === phase).length;
      return acc;
    }, {} as Record<SandboxPhase, number>);
  }, [sandboxes]);

  const selectedSandbox = sandboxes.find((sb) => sb.id === selectedId) ?? null;

  const connectKey = () => {
    setApiKey(apiKeyDraft.trim());
    if (apiKeyDraft.trim()) {
      window.localStorage.setItem("sandbox.apiKey", apiKeyDraft.trim());
    }
  };

  const invokeAction = async (action: string) => {
    if (!selectedSandbox || !apiKey) return;
    setActionBusy(true);
    try {
      await apiRequest(`/sandboxes/${selectedSandbox.id}/actions`, {
        method: "POST",
        apiKey,
        body: { action },
      });
      setStatusMessage(`Action ${action} accepted`);
    } catch (err) {
      setStatusMessage((err as Error).message);
    } finally {
      setActionBusy(false);
    }
  };

  const replicateSandbox = async () => {
    if (!selectedSandbox || !apiKey) return;
    setActionBusy(true);
    try {
      await apiRequest(`/sandboxes/${selectedSandbox.id}/replicate`, {
        method: "POST",
        apiKey,
      });
      setStatusMessage("Sandbox replicated");
    } catch (err) {
      setStatusMessage((err as Error).message);
    } finally {
      setActionBusy(false);
    }
  };

  return (
    <div className="app-shell">
      <header>
        <div>
          <h1>Sandboxes</h1>
          <p className="muted">
            Observe and manage on-demand environments per API key tenant.
          </p>
        </div>
        <div className="auth-box">
          <input
            value={apiKeyDraft}
            placeholder="Paste API key"
            onChange={(e) => setApiKeyDraft(e.target.value)}
          />
          <button onClick={connectKey} disabled={!apiKeyDraft.trim()}>
            Connect
          </button>
        </div>
      </header>

      {statusMessage && (
        <div className="banner" onClick={() => setStatusMessage(null)}>
          {statusMessage}
        </div>
      )}

      {!apiKey && (
        <div className="empty-state">
          <p>Sign up via the API and paste your API key to start observing sandboxes.</p>
        </div>
      )}

      {apiKey && (
        <main className="layout">
          <section className="panel">
            <div className="panel-header">
              <h2>Sandboxes</h2>
              <select
                value={phaseFilter}
                onChange={(e) =>
                  setPhaseFilter(e.target.value as SandboxPhase | "all")
                }
              >
                <option value="all">All statuses</option>
                {PHASES.map((phase) => (
                  <option key={phase} value={phase}>
                    {phase}
                  </option>
                ))}
              </select>
            </div>

            <div className="stats-row">
              {PHASES.map((phase) => (
                <div key={phase} className="stat-chip">
                  <span>{phase}</span>
                  <strong>{stats[phase]}</strong>
                </div>
              ))}
            </div>

            <ul className="sandbox-list">
              {filteredSandboxes.map((sandbox) => (
                <li
                  key={sandbox.id}
                  className={
                    sandbox.id === selectedId ? "sandbox-card selected" : "sandbox-card"
                  }
                  onClick={() => setSelectedId(sandbox.id)}
                >
                  <div>
                    <h3>{sandbox.name}</h3>
                    <p className="muted">{sandbox.id}</p>
                  </div>
                  <div className={`badge ${sandbox.phase}`}>{sandbox.phase}</div>
                  <p>{sandbox.message}</p>
                  <small>
                    Updated {new Date(sandbox.updated_at).toLocaleTimeString()}
                  </small>
                </li>
              ))}
              {!filteredSandboxes.length && (
                <li className="sandbox-card empty">No sandboxes match this filter.</li>
              )}
            </ul>
          </section>

          <section className="panel">
            {selectedSandbox ? (
              <>
                <div className="panel-header">
                  <h2>{selectedSandbox.name}</h2>
                  <div className="actions">
                    <button onClick={() => invokeAction("start")} disabled={actionBusy}>
                      Start
                    </button>
                    <button onClick={() => invokeAction("stop")} disabled={actionBusy}>
                      Stop
                    </button>
                    <button
                      onClick={() => invokeAction("restart")}
                      disabled={actionBusy}
                    >
                      Restart
                    </button>
                    <button
                      className="danger"
                      onClick={() => invokeAction("destroy")}
                      disabled={actionBusy}
                    >
                      Destroy
                    </button>
                    <button onClick={replicateSandbox} disabled={actionBusy}>
                      Replicate
                    </button>
                  </div>
                </div>
                <div className="detail-grid">
                  <div>
                    <h4>Status</h4>
                    <p className={`badge ${selectedSandbox.phase}`}>
                      {selectedSandbox.phase}
                    </p>
                    <p>{selectedSandbox.message}</p>
                  </div>
                  <div>
                    <h4>Endpoints</h4>
                    {Object.entries(selectedSandbox.endpoints).map(([label, url]) => (
                      <a key={label} href={url} target="_blank" rel="noreferrer">
                        {label}: {url}
                      </a>
                    ))}
                    {!Object.keys(selectedSandbox.endpoints).length && (
                      <p className="muted">No endpoints yet</p>
                    )}
                  </div>
                </div>
                <div className="detail-grid">
                  <div>
                    <h4>Events</h4>
                    <ul className="timeline">
                      {events.map((event) => (
                        <li key={event.id}>
                          <span>{new Date(event.created_at).toLocaleTimeString()}</span>
                          <strong>{event.event_type}</strong>
                          <p>{event.message}</p>
                        </li>
                      ))}
                      {!events.length && <li>No events recorded</li>}
                    </ul>
                  </div>
                  <div>
                    <h4>Live Logs</h4>
                    <div className="log-window">
                      {logs.map((line, idx) => (
                        <pre key={`${line.ts}-${idx}`}>
                          [{new Date(line.ts).toLocaleTimeString()}] {line.text}
                        </pre>
                      ))}
                    </div>
                  </div>
                </div>
              </>
            ) : (
              <div className="empty-state">
                Select a sandbox to view details.
              </div>
            )}
          </section>
        </main>
      )}
    </div>
  );
}

export default App;
