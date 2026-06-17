import { Folder, Plus, FlaskConical } from "lucide-react";

export default function WorkspaceHome({ onCreateProject, onOpenProjects }) {
  return (
    <section className="workspace-home">
      <div className="get-started">
        <p className="workspace-label">WORKSPACE</p>
        <h1>Get Started</h1>
        <p>Select or create a project.</p>

        <div className="start-options">
          <button className="start-card" onClick={onCreateProject}>
            <span>
              <Plus size={18} />
            </span>
            <div>
              <h3>Create Project</h3>
              <p>Set up a new Hylos project from scratch.</p>
            </div>
          </button>

          <button className="start-card" onClick={onOpenProjects}>
            <span>
              <Folder size={18} />
            </span>
            <div>
              <h3>Projects</h3>
              <p>Browse and open existing projects.</p>
            </div>
          </button>

          <button className="start-card">
            <span>
              <FlaskConical size={18} />
            </span>
            <div>
              <h3>Explore Sample Data</h3>
              <p>Start with a ready-to-use sample workflow.</p>
            </div>
          </button>
        </div>
      </div>
    </section>
  );
}