import { useState } from "react";
import { Search } from "lucide-react";

export default function HylosInputPanel({ onOutputCreated }) {
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [hylosQuery, setHylosQuery] = useState("");

  const handleGenerate = async () => {
    if (!query.trim()) return;

    try {
      setLoading(true);

      const response = await fetch("http://localhost:8000/hylos/generate", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ query }),
      });

      const data = await response.json();

      setHylosQuery(data.hylos_query);

      onOutputCreated?.({
        id: Date.now(),
        name: "hylos_query.hy",
        type: "hylos_query",
        content: data.hylos_query,
        created_at: new Date().toISOString(),
      });
    } catch (error) {
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="hylos-input-panel">
      <h3>Hylos Query</h3>

      <textarea
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        placeholder="Ask Hylos what you want to design or analyze..."
      />

      <button
        className="new-project-btn"
        onClick={handleGenerate}
        disabled={loading}
      >
        <Search size={16} />
        {loading ? " Generating..." : " Generate"}
      </button>

      {hylosQuery && (
        <div className="hylos-output">
          <h4>Generated Hylos Query</h4>
          <pre>{hylosQuery}</pre>
        </div>
      )}
    </div>
  );
}