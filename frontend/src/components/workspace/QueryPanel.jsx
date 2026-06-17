export default function QueryPanel() {
  return (
    <div className="workspace-panel">
      <h2>Natural Language Query</h2>

      <textarea
        className="query-input"
        placeholder="Describe the material design goal..."
      />

      <button className="primary-btn">Generate Semantic IR</button>
    </div>
  );
}