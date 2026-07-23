import { useEffect, useRef, useState } from "react";
import { Search } from "lucide-react";
import { API_BASE_URL } from "../../api";

export default function HylosInputPanel({
  projectId,
  datasetLoading = false,
  hasDataset = false,
  onOutputCreated,
}) {
  const [query, setQuery] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const endRef = useRef(null);
  const inputUnavailable = !projectId || datasetLoading || !hasDataset;
  const inputUnavailableMessage = datasetLoading
    ? "Loading this project's dataset..."
    : !projectId
      ? "Select a project to begin."
      : "Upload a CSV dataset before submitting a Hylos request.";

  useEffect(() => {
    let cancelled = false;

    const loadMessages = async () => {
      setLoadingHistory(true);
      setMessages([]);
      try {
        const response = await fetch(
          `${API_BASE_URL}/conversation/${projectId}/messages`
        );
        const data = await response.json();
        if (cancelled) return;
        if (!data.success) {
          setMessages([{
            id: "history-error",
            role: "assistant",
            message_type: "error",
            content: data.error || "Could not load this conversation.",
          }]);
          return;
        }
        setMessages(data.messages || []);
      } catch {
        if (!cancelled) {
          setMessages([{
            id: "history-network-error",
            role: "assistant",
            message_type: "error",
            content: "Network failure while loading this conversation.",
          }]);
        }
      } finally {
        if (!cancelled) setLoadingHistory(false);
      }
    };

    if (projectId) loadMessages();
    return () => {
      cancelled = true;
    };
  }, [projectId]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loadingHistory]);

  const handleGenerate = async () => {
    const text = query.trim();
    if (!text || inputUnavailable || loading) return;

    const nonce = Date.now();
    const optimisticUser = {
      id: `pending-user-${nonce}`,
      role: "user",
      message_type: "natural_language",
      content: text,
      pending: true,
    };
    const pendingAssistant = {
      id: `pending-assistant-${nonce}`,
      role: "assistant",
      message_type: "loading",
      content: "Converting your request into Hylos...",
      pending: true,
    };

    setMessages((previous) => [...previous, optimisticUser, pendingAssistant]);
    setQuery("");
    setLoading(true);

    try {
      const response = await fetch(`${API_BASE_URL}/hylos/generate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: text, project_id: projectId }),
      });
      const data = await response.json();
      setMessages((previous) => {
        const settled = previous.filter(
          (message) => message.id !== optimisticUser.id && message.id !== pendingAssistant.id
        );
        if (!data.hylos_query) return [...settled, optimisticUser];
        return [...settled, optimisticUser, {
          id: `hylos-${nonce}`,
          role: "assistant",
          message_type: "hylos_query",
          content: data.hylos_query,
        }];
      });

      if (data.hylos_query) {
        onOutputCreated?.({
          id: nonce,
          name: `hylos_query_${nonce}.json`,
          type: "hylos_query",
          content: data.hylos_query,
          created_at: new Date().toISOString(),
        });
      }
    } catch {
      setMessages((previous) => previous
        .filter((message) => message.id !== pendingAssistant.id)
        .concat({
          id: `network-error-${nonce}`,
          role: "assistant",
          message_type: "error",
          content: "Network failure while contacting Hylos. Please try again.",
        }));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="hylos-root-panel">
      <div className="hylos-conversation" aria-live="polite">
        {!loadingHistory && messages.length === 0 && (
          <div className="hylos-empty-state">
            <h2>What would you like to design?</h2>
            <p>Ask for candidates using fields from the uploaded CSV.</p>
          </div>
        )}

        {loadingHistory && <div className="hylos-loading-message">Loading conversation...</div>}

        {messages.filter((message) => message.role === "user" || message.message_type === "hylos_query").map((message) => {
          return (
          <div key={message.id} className={`hylos-message-row ${message.role}`}>
            <div className={`hylos-message ${message.message_type}`}>
              <span className="hylos-message-role">
                {message.role === "user" ? "You" : "Hylos"}
              </span>
              {message.message_type === "hylos_query" ? (
                <pre>{message.content}</pre>
              ) : (
                <p>{message.content}</p>
              )}
            </div>
          </div>
          );
        })}
        <div ref={endRef} />
      </div>

      <div className="hylos-input-panel">
        {inputUnavailable && (
          <p className="hylos-input-unavailable" role="status">
            {inputUnavailableMessage}
          </p>
        )}
        <textarea
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey) {
              event.preventDefault();
              handleGenerate();
            }
          }}
          placeholder={inputUnavailable ? inputUnavailableMessage : "Ask Hylos what you want to design or analyze..."}
          disabled={loading || inputUnavailable}
        />
        <button
          className="new-project-btn"
          onClick={handleGenerate}
          disabled={loading || inputUnavailable || !query.trim()}
        >
          <Search size={16} />
          {loading ? " Generating..." : " Generate"}
        </button>
      </div>
    </div>
  );
}
