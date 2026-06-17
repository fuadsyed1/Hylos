import { Folder, Upload } from "lucide-react";

export default function DatasetsView({ datasets, onUpload }) {
  return (
    <section className="workspace-home">
      <div className="get-started">
        <p className="workspace-label">PROJECT FOLDER</p>
        <h1>Original Datasets</h1>

        <div className="recent-projects">
          <div className="recent-header">
            <h3>Datasets</h3>
            <button className="new-project-btn" onClick={onUpload}>
              <Upload size={16} /> Upload Dataset
            </button>
          </div>

          {datasets.length === 0 ? (
            <p>No datasets uploaded yet.</p>
          ) : (
            <div className="dataset-list">
              {datasets.map((dataset) => (
                <div className="dataset-row" key={dataset.id}>
                  <Folder size={15} />
                  <span>{dataset.name}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}