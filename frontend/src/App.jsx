import { useEffect, useMemo, useState } from "react";
import {
  clearSession,
  readChatHistory,
  readSession,
  writeSession,
} from "./auth";

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
const LOADING_STAGES = [
  "Thinking...",
  "Retrieving documents...",
  "Ranking context...",
  "Generating answer...",
];
const DEMO_ACCOUNTS = [
  { username: "admin", password: "admin123", role: "admin" },
  { username: "manager", password: "manager123", role: "manager" },
  { username: "employee", password: "employee123", role: "employee" },
];

const formatUsage = (usage) => {
  if (!usage || !usage.total_tokens) return null;

  const promptTokens = Number(usage.prompt_tokens || 0);
  const completionTokens = Number(usage.completion_tokens || 0);
  const totalTokens = Number(
    usage.total_tokens || promptTokens + completionTokens,
  );
  const inputCost = promptTokens * 0.00000015;
  const outputCost = completionTokens * 0.0000006;
  const totalCost = inputCost + outputCost;

  return {
    promptTokens,
    completionTokens,
    totalTokens,
    estimatedCostUsd: totalCost,
  };
};

const shortenText = (text, maxLength = 38) => {
  if (!text) return "New chat";
  const clean = text.replace(/\s+/g, " ").trim();
  return clean.length > maxLength
    ? `${clean.slice(0, maxLength).trim()}...`
    : clean;
};

const toChatMessages = (history = []) =>
  history.flatMap((item) => [
    { role: "user", content: item.question },
    { role: "assistant", content: item.answer },
  ]);

function App() {
  const [session, setSession] = useState(readSession());
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("admin123");
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState(readChatHistory());
  const [answer, setAnswer] = useState("");
  const [loading, setLoading] = useState(false);
  const [loadingStage, setLoadingStage] = useState(0);
  const [usage, setUsage] = useState(null);
  const [error, setError] = useState("");
  const [loginError, setLoginError] = useState("");

  const role = session?.role || "employee";
  const isAdmin = role === "admin";
  const isManager = role === "manager" || isAdmin;

  const historyEntries = useMemo(
    () =>
      messages
        .filter((msg) => msg.role === "user")
        .slice(-8)
        .reverse()
        .map((msg, index) => ({
          id: `${msg.content.slice(0, 12)}-${index}`,
          title: shortenText(msg.content),
          preview: msg.content,
        })),
    [messages],
  );

  const loadUserHistory = async (token, usernameValue) => {
    if (!token || !usernameValue) return;

    try {
      const response = await fetch(
        `${API_URL}/auth/history?token=${encodeURIComponent(token)}`,
      );
      if (!response.ok) return;
      const data = await response.json();
      const history = Array.isArray(data.history) ? data.history : [];
      setMessages(toChatMessages(history));
    } catch (err) {
      console.warn("Failed to load user chat history", err);
    }
  };

  useEffect(() => {
    if (!session) return;
    const nextSession = { ...session, messages };
    writeSession(nextSession);
  }, [messages, session]);

  useEffect(() => {
    if (!session?.token) return;
    loadUserHistory(session.token, session.username);
  }, [session?.token]);

  useEffect(() => {
    if (!loading) return undefined;

    const timer = setInterval(() => {
      setLoadingStage((prev) => (prev + 1) % LOADING_STAGES.length);
    }, 950);

    return () => clearInterval(timer);
  }, [loading]);

  const authenticate = async (nextUsername, nextPassword) => {
    const response = await fetch(`${API_URL}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username: nextUsername, password: nextPassword }),
    });

    if (!response.ok) {
      throw new Error("Invalid username or password");
    }

    const data = await response.json();
    const nextSession = {
      token: data.token,
      username: data.username,
      role: data.role,
      messages: [],
    };

    writeSession(nextSession);
    setSession(nextSession);
    setMessages([]);
    setAnswer("");
    setError("");
    await loadUserHistory(data.token, data.username);
    return data;
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    setLoginError("");

    try {
      await authenticate(username, password);
    } catch (err) {
      setLoginError(err.message || "Login failed. Please try again.");
    }
  };

  const handleQuickLogin = async (account) => {
    setUsername(account.username);
    setPassword(account.password);
    setLoginError("");
    try {
      await authenticate(account.username, account.password);
    } catch (err) {
      setLoginError(err.message || "Login failed. Please try again.");
    }
  };

  const handleLogout = () => {
    clearSession();
    setSession(null);
    setMessages([]);
    setAnswer("");
    setError("");
    setLoginError("");
  };

  const handleNewChat = () => {
    setMessages([]);
    setAnswer("");
    setUsage(null);
    setQuestion("");
    setError("");
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!question.trim()) return;
    if (!session?.token) {
      setError("Please login before asking a question.");
      return;
    }

    setLoading(true);
    setLoadingStage(0);
    setError("");
    setAnswer("");
    setUsage(null);
    const userMessage = { role: "user", content: question };
    const pendingAssistant = { role: "assistant", content: "" };
    setMessages((prev) => [...prev, userMessage, pendingAssistant]);

    try {
      const response = await fetch(`${API_URL}/query/stream`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "x-user-role": role,
          Authorization: `Bearer ${session.token}`,
        },
        body: JSON.stringify({ question }),
      });

      if (!response.ok) {
        const detail = await response.text();
        throw new Error(detail || "Request failed");
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let streamedAnswer = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const chunks = buffer.split("\n\n");
        buffer = chunks.pop() || "";

        for (const chunk of chunks) {
          const trimmed = chunk.trim();
          if (!trimmed.startsWith("data:")) continue;

          const payload = trimmed.replace(/^data:\s*/, "");
          if (!payload) continue;

          try {
            const event = JSON.parse(payload);
            if (event.type === "status" && event.text) {
              const index = LOADING_STAGES.indexOf(event.text);
              if (index >= 0) {
                setLoadingStage(index);
              }
            }

            if (event.type === "answer" && event.text) {
              streamedAnswer += event.text;
              setAnswer((prev) => prev + event.text);
              setMessages((prev) => {
                const next = [...prev];
                const last = next[next.length - 1];
                if (last && last.role === "assistant") {
                  last.content = streamedAnswer;
                }
                return next;
              });
            }

            if (event.type === "usage") {
              setUsage(formatUsage(event.usage));
            }
          } catch (err) {
            console.error("Failed to parse stream event", err, payload);
          }
        }
      }
    } catch (err) {
      setError(
        err.message ||
          "Unable to reach the backend. Please start the FastAPI app first.",
      );
      setAnswer("");
      setUsage(null);
    } finally {
      setLoading(false);
      setQuestion("");
    }
  };

  if (!session) {
    return (
      <div className="app-shell login-shell">
        <aside className="sidebar login-sidebar">
          <div className="brand-row">
            <div className="brand-mark">AI</div>
            <div>
              <h2>RAG Assistant</h2>
            </div>
          </div>

          <div className="user-card login-card">
            <div className="user-avatar">S</div>
            <div>
              <div className="user-name">Secure workspace</div>
              <div className="user-role">login required</div>
            </div>
          </div>

          <div className="demo-box">
            <strong>Demo accounts</strong>
            <div className="login-choice-grid">
              {DEMO_ACCOUNTS.map((account) => (
                <button
                  key={account.username}
                  type="button"
                  className="preset-button"
                  onClick={() => handleQuickLogin(account)}
                >
                  {account.username}
                </button>
              ))}
            </div>
          </div>
        </aside>

        <main className="chat-panel login-panel">
          <div className="login-panel-content">
            <p className="eyebrow">Welcome back</p>
            <h1>Secure RAG Login</h1>
            <p>Please sign in to access the knowledge assistant.</p>

            <form onSubmit={handleLogin} className="login-form">
              <label>
                Username
                <input
                  type="text"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  autoComplete="username"
                />
              </label>

              <label>
                Password
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  autoComplete="current-password"
                />
              </label>

              <button type="submit">Login</button>
            </form>

            {loginError && <div className="error">{loginError}</div>}
          </div>
        </main>
      </div>
    );
  }

  return (
    <div className="app-shell workspace-shell">
      <aside className="sidebar">
        <div className="brand-row">
          <div className="brand-mark">AI</div>
          <div>
            <h2>RAG Assistant</h2>
          </div>
        </div>

        <button
          type="button"
          className="new-chat-button"
          onClick={handleNewChat}
        >
          + New chat
        </button>

        <div className="user-card">
          <div className="user-avatar">
            {session.username?.charAt(0).toUpperCase() || "U"}
          </div>
          <div className="user-meta">
            <div className="user-name">{session.username}</div>
            <div className="user-role">{role}</div>
          </div>
          <button type="button" className="ghost-button" onClick={handleLogout}>
            Logout
          </button>
        </div>

        <div className="history-section">
          <div className="section-title">Recent chats</div>
          <ul className="history-list">
            {historyEntries.length === 0 ? (
              <li className="history-empty">No chat history yet</li>
            ) : (
              historyEntries.map((entry) => (
                <li key={entry.id} className="history-item">
                  <button
                    type="button"
                    onClick={() => setQuestion(entry.preview)}
                  >
                    {entry.title}
                  </button>
                </li>
              ))
            )}
          </ul>
        </div>

        <div className="switcher-box">
          <div className="section-title">Switch user</div>
          <div className="login-choice-grid compact-grid">
            {DEMO_ACCOUNTS.map((account) => (
              <button
                key={account.username}
                type="button"
                className={`preset-button ${session.username === account.username ? "active" : ""}`}
                onClick={() => handleQuickLogin(account)}
              >
                {account.username}
              </button>
            ))}
          </div>
        </div>
      </aside>

      <main className="chat-panel">
        <header className="topbar">
          <div>
            <p className="eyebrow">Knowledge workspace</p>
            <h1>Assistant</h1>
          </div>

          <div className="status-pill">
            {isAdmin ? "Admin" : isManager ? "Manager" : "Employee"}
          </div>
        </header>

        <div className="chat-box">
          {messages.length === 0 && !loading ? (
            <div className="empty-chat">
              <h3>How can I help?</h3>
              <p>
                Ask about policies, support workflows, or knowledge base
                answers.
              </p>
            </div>
          ) : (
            messages.map((msg, index) => (
              <div
                key={`${msg.role}-${index}`}
                className={`message ${msg.role}`}
              >
                <div className="message-bubble">
                  <strong>{msg.role === "user" ? "You" : "Assistant"}</strong>
                  <p>
                    {msg.content ||
                      (loading && index === messages.length - 1
                        ? LOADING_STAGES[loadingStage]
                        : "")}
                  </p>
                </div>
              </div>
            ))
          )}

          {loading && (
            <div className="loading-box" aria-live="polite">
              <div className="loading-dots">
                <span />
                <span />
                <span />
              </div>
              <strong>{LOADING_STAGES[loadingStage]}</strong>
            </div>
          )}

          {usage && (
            <div className="usage-box">
              <strong>Token usage</strong>
              <div>Input: {usage.promptTokens}</div>
              <div>Output: {usage.completionTokens}</div>
              <div>Total: {usage.totalTokens}</div>
              <div>Estimated cost: ${usage.estimatedCostUsd.toFixed(6)}</div>
            </div>
          )}
        </div>

        <form onSubmit={handleSubmit} className="composer">
          <textarea
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Message the assistant..."
            rows={3}
            disabled={!session}
          />

          <div className="action-row">
            <button type="submit" disabled={loading || !question.trim()}>
              {loading ? "Processing..." : "Send"}
            </button>
            {isAdmin && (
              <button type="button" className="secondary-button" disabled>
                Admin policy review
              </button>
            )}
            {isManager && !isAdmin && (
              <button type="button" className="secondary-button" disabled>
                Manager review
              </button>
            )}
          </div>
        </form>

        {error && <div className="error">{error}</div>}
      </main>
    </div>
  );
}

export default App;
