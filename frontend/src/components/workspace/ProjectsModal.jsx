import { Search, Star, X, Folder } from "lucide-react";

export default function ProjectsModal({
  isOpen,
  onClose,
  projects = [],
  onSelectProject,
}) {
  if (!isOpen) return null;

  return (
    <div className="modal-overlay">
      <div className="projects-modal">
        <div className="projects-modal-header">
          <h2>My Projects</h2>

          <button className="modal-close-btn" onClick={onClose}>
            <X size={18} />
          </button>
        </div>

        <div className="projects-search-row">
          <div className="projects-search-box">
            <Search size={16} />
            <input placeholder="Search projects..." />
          </div>

          <button className="star-btn">
            <Star size={17} />
          </button>
        </div>

        {projects.length === 0 ? (
          <div className="projects-empty-state">
            No projects yet.
          </div>
        ) : (
          <div className="projects-list">
            {projects.map((project) => (
              <button
                key={project.id}
                className="project-list-item"
                onClick={() => onSelectProject(project)}
              >
                <Folder size={16} />
                <span>{project.name}</span>
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}