import { Folder } from "lucide-react";

export default function OutputsView({ outputs }) {
  return (
    <section className="workspace-home">
      <div className="get-started">
        <p className="workspace-label">PROJECT FOLDER</p>
        <h1>Outputs</h1>

        <div className="recent-projects">
          <div className="recent-header">
            <h3>Generated Outputs</h3>
          </div>

          {outputs.length === 0 ? (
            <p>No outputs generated yet.</p>
          ) : (
            <div className="dataset-list">
              {outputs.map((output) => (
                <div className="dataset-row" key={output.id}>
                  <Folder size={15} />
                  <span>{output.name}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}