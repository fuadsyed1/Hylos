import { useState } from "react";
import { Search } from "lucide-react";

export default function HylosInputPanel({ projectId, onOutputCreated }) {
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [hylosQuery, setHylosQuery] = useState("");

  const handleGenerate = async () => {
    if (!query.trim() || !projectId) return;

    try {
      setLoading(true);

      const response = await fetch("http://localhost:8000/hylos/generate", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          query,
          project_id: projectId,
          user_id: Number(localStorage.getItem("user_id")),
        }),
      });

      const data = await response.json();

      if (!data.success) {
        console.error(data.error || data.errors);
        return;
      }

      setHylosQuery(data.hylos_query);

      onOutputCreated?.({
        id: data.output?.id || Date.now(),
        name: data.output?.name
          ? `${data.output.name}.json`
          : `hylos_query_${Date.now()}.json`,
        type: "hylos_query",
        content: data.hylos_query,
        file_path: data.output?.file_path,
        created_at: new Date().toISOString(),
      });
    } catch (error) {
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="hylos-root-panel">
      <div className="hylos-result-area">
        {hylosQuery && (
          <div className="hylos-output-card">
            <h3>Generated Hylos Query</h3>
            <pre>{hylosQuery}</pre>
          </div>
        )}
      </div>

      <div className="hylos-input-panel">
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
      </div>
    </div>
  );
}