import { Search } from "lucide-react";

export default function HylosInputPanel() {
  return (
    <div className="hylos-input-panel">
      <h3>Hylos Query</h3>
      <textarea placeholder="Ask Hylos what you want to design or analyze..." />
      <button className="new-project-btn">
        <Search size={16} /> Generate
      </button>
    </div>
  );
}