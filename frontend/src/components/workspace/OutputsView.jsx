import { FileText } from "lucide-react";
import ResultTable from "./ResultTable";

export default function OutputsView({ outputs, error }) {
  return (
    <section className="workspace-home">
      <div className="get-started">
        <p className="workspace-label">PROJECT FOLDER</p>
        <h1>Outputs</h1>

        <div className="recent-projects">
          <div className="recent-header">
            <h3>Generated Hylos Queries</h3>
          </div>

          {error ? (
            <p className="workspace-error">{error}</p>
          ) : outputs.length === 0 ? (
            <p>No Hylos queries generated yet.</p>
          ) : (
            <div className="dataset-list">
              {outputs.map((output) => (
                <div className="dataset-row" key={output.id}>
                  <FileText size={15} />
                  <div>
                    <span>{output.name}</span>
                    <ResultTable result={output.result} hylosQuery={output.content} />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
