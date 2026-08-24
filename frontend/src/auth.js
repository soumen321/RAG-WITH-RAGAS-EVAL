const STORAGE_KEY = "rag_auth_session";

export function readSession() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function writeSession(session) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(session));
}

export function clearSession() {
  localStorage.removeItem(STORAGE_KEY);
}

export function readChatHistory() {
  const session = readSession();
  return Array.isArray(session?.messages) ? session.messages : [];
}

export function writeChatHistory(messages) {
  const session = readSession();
  const nextSession = { ...(session || {}), messages };
  writeSession(nextSession);
  return nextSession;
}

export function getAuthHeaders() {
  const session = readSession();
  return session && session.token
    ? { Authorization: `Bearer ${session.token}` }
    : {};
}
