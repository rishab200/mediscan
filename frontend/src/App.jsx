import React, { useMemo, useState } from "react";
import "./App.css";

const API_BASE_URL = (import.meta.env.VITE_API_URL || "/api").replace(/\/$/, "");

const Icons = {
  Upload: () => (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
  ),
  File: () => (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/><polyline points="14.5 2 14.5 7.5 20 7.5"/></svg>
  ),
  Check: () => (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="20 6 9 17 4 12"/></svg>
  ),
  Alert: () => (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
  ),
  Activity: () => (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>
  ),
  LogOut: () => (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/></svg>
  )
};

const emptyResult = {
  report_type: "",
  conditions: { active: [], past: [] },
  procedures: [],
  issues: [],
  explanation: "",
  diet: [],
  exercise: [],
};

function normaliseItems(items) {
  if (!Array.isArray(items)) return [];
  return items.map(item => {
    if (!item) return "";
    if (typeof item === "object") return item.name || item.test || item.condition || item.issue || item.value || JSON.stringify(item);
    return String(item);
  }).filter(Boolean);
}

function StatCard({ label, value, icon: Icon }) {
  return (
    <div className="stat-card">
      <div className="stat-label">{label}</div>
      <div className="stat-value">{value}</div>
    </div>
  );
}

function ChipList({ items, empty, tone = "neutral" }) {
  const values = normaliseItems(items);
  if (!values.length) return <p className="empty-text">{empty}</p>;
  return (
    <div className="chips-container">
      {values.map((item, index) => (
        <span className={`chip chip-${tone}`} key={`${item}-${index}`}>{item}</span>
      ))}
    </div>
  );
}

function ResultPanel({ result }) {
  const data = result || emptyResult;
  const active = data.conditions?.active || [];
  const past = data.conditions?.past || [];
  const reportType = data.report_type ? data.report_type.replaceAll("_", " ") : "Medical Report";

  return (
    <section className="glass results">
      <div className="section-head">
        <span className="kicker">Analysis Output</span>
        <h2>{reportType}</h2>
      </div>

      <div className="stats-grid">
        <StatCard label="Active Conditions" value={normaliseItems(active).length} />
        <StatCard label="Past Conditions" value={normaliseItems(past).length} />
        <StatCard label="Critical Issues" value={normaliseItems(data.issues).length} />
        <StatCard label="Procedures" value={normaliseItems(data.procedures).length} />
      </div>

      <div className="summary-box">
        <h3>Medical Summary</h3>
        <p className="summary-text">{data.explanation || "No summary available."}</p>
      </div>

      <div className="cards-grid">
        <article className="detail-card">
          <h3><Icons.Activity /> Active Conditions</h3>
          <ChipList items={active} empty="No active conditions found" tone="danger" />
        </article>
        <article className="detail-card">
          <h3><Icons.Check /> Past Conditions</h3>
          <ChipList items={past} empty="No past conditions found" tone="warning" />
        </article>
        <article className="detail-card">
          <h3><Icons.Alert /> Critical Issues</h3>
          <ChipList items={data.issues} empty="No critical issues identified" tone="danger" />
        </article>
        <article className="detail-card">
          <h3><Icons.File /> Procedures</h3>
          <ChipList items={data.procedures} empty="No procedures listed" tone="info" />
        </article>
        <article className="detail-card">
          <h3><Icons.Check /> Recommended Diet</h3>
          <ChipList items={data.diet} empty="No specific diet recommendations" tone="success" />
        </article>
        <article className="detail-card">
          <h3><Icons.Activity /> Exercise Plan</h3>
          <ChipList items={data.exercise} empty="No specific exercise plan" tone="info" />
        </article>
      </div>
    </section>
  );
}

function ChatPanel({ docId, query, onQueryChange, onSubmit, loading, error, enabled, messages }) {
  function renderChatText(text) {
    const rules = [
      { pattern: /consult a doctor/gi, className: "highlight-urgent" },
      { pattern: /higher than|lower than|outside of the normal range|outside of range/gi, className: "highlight-warning" },
      { pattern: /normal range/gi, className: "highlight-info" },
      { pattern: /Eosinophil|Absolute Count|Differential Count|W\.B\.C\.|W\.B\.C/gi, className: "highlight-term" },
      { pattern: /\d+(?:\.\d+)?%/g, className: "highlight-number" },
      { pattern: /\b\d+\b/g, className: "highlight-number" },
    ];

    const combined = new RegExp(rules.map(rule => rule.pattern.source).join("|"), "gi");
    const nodes = [];
    let lastIndex = 0;
    let match;

    while ((match = combined.exec(text)) !== null) {
      if (match.index > lastIndex) {
        nodes.push(text.slice(lastIndex, match.index));
      }
      const matchedText = match[0];
      const rule = rules.find(r => {
        const flags = r.pattern.flags.replace(/g/g, "");
        return new RegExp(r.pattern.source, flags).test(matchedText);
      });
      nodes.push(
        <span key={`${lastIndex}-${match.index}`} className={rule?.className || "highlight-info"}>
          {matchedText}
        </span>
      );
      lastIndex = combined.lastIndex;
    }

    if (lastIndex < text.length) {
      nodes.push(text.slice(lastIndex));
    }

    return nodes.map((node, idx) => (typeof node === "string" ? <span key={idx}>{node}</span> : <React.Fragment key={idx}>{node}</React.Fragment>));
  }

  return (
    <section className="glass chat-shell">
      <div className="chat-panel">
        <div className="chat-panel-header">
          <div>
            <span className="kicker">Medical AI Chat</span>
            <h2>Talk to the assistant</h2>
          </div>
          {docId && <div className="chat-status">Report ready • ID {docId}</div>}
        </div>

        <div className="chat-body">
          <div className="message-list">
            {messages.length === 0 ? (
              <div className="chat-empty">
                <p>Ask a question to start the chat. The assistant will answer using your report.</p>
              </div>
            ) : (
              messages.map((message, index) => (
                <div key={index} className={`message-item ${message.role}`}>
                  <div className="message-bubble">
                    <p>{renderChatText(message.text)}</p>
                  </div>
                </div>
              ))
            )}
          </div>

          <div className="chat-input-container">
            <form className="chat-form" onSubmit={onSubmit}>
              <input
                type="text"
                placeholder={enabled ? "Type your question..." : "Analyse a report first to start chat"}
                value={query}
                onChange={e => onQueryChange(e.target.value)}
                disabled={!enabled || loading}
              />
              <button className="primary-button" type="submit" disabled={!enabled || loading || !query.trim()}>
                {loading ? "Sending..." : "Send"}
              </button>
            </form>
            {error && <div className="error-alert chat-error">{error}</div>}
          </div>
        </div>
      </div>
    </section>
  );
}

function App() {
  const [authMode, setAuthMode] = useState("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [token, setToken] = useState("");
  const [authMessage, setAuthMessage] = useState("");
  const [authLoading, setAuthLoading] = useState(false);

  const [file, setFile] = useState(null);
  const [result, setResult] = useState(null);
  const [docId, setDocId] = useState("");
  const [chatQuery, setChatQuery] = useState("");
  const [messages, setMessages] = useState([]);
  const [chatError, setChatError] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [chatLoading, setChatLoading] = useState(false);
  const [page, setPage] = useState("home");
  const isLoggedIn = Boolean(token);

  async function submitAuth(event) {
    event.preventDefault();
    setAuthLoading(true);
    setAuthMessage("");
    try {
      const response = await fetch(`${API_BASE_URL}/${authMode}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Authentication failed");
      if (authMode === "login") {
        setToken(data.access_token);
        setAuthMessage("Welcome back!");
      } else {
        setAuthMessage("Account created! Please login.");
        setAuthMode("login");
      }
    } catch (err) {
      setAuthMessage(err.message);
    } finally {
      setAuthLoading(false);
    }
  }

  function handleFileChange(e) {
    const selected = e.target.files?.[0];
    setError("");
    setResult(null);
    setDocId("");
    setChatQuery("");
    setMessages([]);
    setChatError("");
    if (selected && ["application/pdf", "image/png", "image/jpeg", "image/jpg"].includes(selected.type)) {
      setFile(selected);
    } else if (selected) {
      setError("Invalid file type. Please upload a PDF or Image.");
    }
  }

  async function analyseReport(e) {
    e.preventDefault();
    if (!file) return setError("Please select a file first.");
    setLoading(true);
    setError("");
    setChatQuery("");
    setMessages([]);
    setChatError("");

    const formData = new FormData();
    formData.append("file", file);
    try {
      const res = await fetch(`${API_BASE_URL}/analyse`, {
        method: "POST",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        body: formData,
      });
      const data = await res.json();
      if (!res.ok || data.error) throw new Error(data.error || "Analysis failed");
      setResult(data.result || data);
      setDocId(data.doc_id || "");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function askQuestion(event) {
    event.preventDefault();
    const question = chatQuery.trim();
    if (!question) return setChatError("Please type a question.");

    setChatError("");
    setChatLoading(true);
    setMessages(prev => [...prev, { role: "user", text: question }]);
    setChatQuery("");

    const params = new URLSearchParams({ query: question });
    if (docId) params.append("doc_id", docId);

    try {
      const res = await fetch(`${API_BASE_URL}/chat?${params.toString()}`, {
        method: "POST",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      const data = await res.json();
      if (!res.ok || data.error) throw new Error(data.error || "Chat failed");
      setMessages(prev => [...prev, { role: "assistant", text: data.answer || "No answer returned." }]);
    } catch (err) {
      setChatError(err.message);
    } finally {
      setChatLoading(false);
    }
  }

  return (
    <main className="app-shell">
      {!isLoggedIn ? (
        <section className="auth-screen">
          <div className="glass auth-card">
            <div className="brand">
              <div className="brand-mark">M</div>
              <h1>MediScan AI</h1>
            </div>
            <form className="auth-form" onSubmit={submitAuth}>
              <div className="toggle">
                <button type="button" className={authMode === "login" ? "active" : ""} onClick={() => setAuthMode("login")}>Login</button>
                <button type="button" className={authMode === "signup" ? "active" : ""} onClick={() => setAuthMode("signup")}>Signup</button>
              </div>
              <label>
                Email Address
                <input type="email" placeholder="name@company.com" value={email} onChange={e => setEmail(e.target.value)} required />
              </label>
              <label>
                Password
                <input type="password" placeholder="••••••••" value={password} onChange={e => setPassword(e.target.value)} required />
              </label>
              <button className="primary-button" type="submit" disabled={authLoading}>
                {authLoading ? "Processing..." : authMode === "login" ? "Sign In" : "Create Account"}
              </button>
              {authMessage && <div className="notice">{authMessage}</div>}
            </form>
          </div>
        </section>
      ) : (
        <section className="analyser-screen">
          <header className="glass top-bar">
            <div className="brand">
              <div className="brand-mark">M</div>
              <h1>MediScan AI</h1>
            </div>
            <div className="session-info">
              <span className="user-email">{email}</span>
              <button className="secondary-button" onClick={() => setToken("")}><Icons.LogOut /> Logout</button>
            </div>
          </header>

          <div className="glass page-navigation">
            <button className={page === "home" ? "secondary-button active" : "secondary-button"} onClick={() => setPage("home")}>Home</button>
            <button
              className={page === "chat" ? "secondary-button active" : "secondary-button"}
              onClick={() => setPage("chat")}
              disabled={!docId && !result}
            >
              Ask your queries
            </button>
          </div>

          {page === "home" && (
            <>
              <section className="glass upload-panel">
                <div className="section-head">
                  <span className="kicker">Smart Diagnosis</span>
                  <h2>Upload Medical Report</h2>
                  <p className="muted">Upload your PDF or medical images for instant AI analysis</p>
                </div>
                <form onSubmit={analyseReport}>
                  <label className="drop-zone">
                    <input type="file" onChange={handleFileChange} />
                    <div className="upload-icon"><Icons.Upload /></div>
                    <strong>{file ? file.name : "Select Document"}</strong>
                    <span className="muted">{file ? `${(file.size / 1024 / 1024).toFixed(2)} MB` : "PDF, PNG, or JPG up to 10MB"}</span>
                  </label>
                  {error && <div className="error-alert">{error}</div>}
                  <button className="primary-button" style={{ marginTop: "2rem", width: "100%", maxWidth: "300px" }} type="submit" disabled={loading || !file}>
                    {loading ? "Analysing Report..." : "Start Analysis"}
                  </button>
                </form>
              </section>

              {result && <ResultPanel result={result} />}
            </>
          )}

          {page === "chat" && (
            <section className="glass chat-page">
              <div className="section-head">
                <span className="kicker">Report Q&A</span>
                <h2>Ask follow-up questions</h2>
                <p className="muted">Use your uploaded report context to get AI-powered answers from your document.</p>
              </div>

              <ChatPanel
                docId={docId}
                query={chatQuery}
                onQueryChange={setChatQuery}
                onSubmit={askQuestion}
                loading={chatLoading}
                error={chatError}
                enabled={Boolean(result || docId)}
                messages={messages}
              />

              {!docId && !result && (
                <div className="notice" style={{ marginTop: "1rem" }}>
                  Upload and analyse a report first to enable the chat assistant.
                </div>
              )}
            </section>
          )}
        </section>
      )}
    </main>
  );
}

export default App;
