import { useState } from "react";
import { Eye, Folder, Pencil, Search, Star, Trash2, X } from "lucide-react";

export default function ProjectsModal({
  isOpen,
  onClose,
  projects,
  onProjectSelect,
  onShowProjectInfo,
  onEditProject,
  onRequestDeleteProject,
  onToggleFavoriteProject,
}) {
  const [searchText, setSearchText] = useState("");
  const [favoriteOnly, setFavoriteOnly] = useState(false);

  if (!isOpen) return null;

  const filteredProjects = projects.filter((project) => {
    const matchesSearch = project.name
      .toLowerCase()
      .includes(searchText.toLowerCase());

    return favoriteOnly ? matchesSearch && project.favorite : matchesSearch;
  });

  return (
    <div className="modal-overlay">
      <div className="projects-modal">
        <div className="projects-modal-header">
          <div className="projects-title">
            <h2>My Projects</h2>
            <span>{projects.length}</span>
          </div>

          <button className="projects-close-btn" onClick={onClose}>
            <X size={18} />
          </button>
        </div>

        <div className="projects-search-row">
          <div className="projects-search-box">
            <Search size={16} />
            <input
              value={searchText}
              onChange={(event) => setSearchText(event.target.value)}
              placeholder="Search projects..."
            />
          </div>

          <button
            className={
              favoriteOnly
                ? "project-star-filter active"
                : "project-star-filter"
            }
            onClick={() => setFavoriteOnly((previous) => !previous)}
          >
            <Star size={17} />
          </button>
        </div>

        <div className="projects-list">
          {filteredProjects.length === 0 ? (
            <div className="projects-empty-state">No projects found.</div>
          ) : (
            filteredProjects.map((project) => (
              <div className="project-list-row" key={project.id}>
                <div 
                  className="project-list-left"
                  onClick={() => onProjectSelect(project)}
                >
                  <div className="project-folder-icon">
                    <Folder size={18} />
                  </div>

                  <div>
                    <h3>{project.name}</h3>
                    <p>{project.createdAt || "6/17/2026"}</p>
                  </div>
                </div>

                <div className="project-list-actions">
                  <button onClick={() => onShowProjectInfo(project)}>
                    <Eye size={15} />
                  </button>

                  <button
                    className={project.favorite ? "active-star" : ""}
                    onClick={() => onToggleFavoriteProject(project.id)}
                  >
                    <Star size={15} />
                  </button>

                  <button onClick={() => onEditProject(project)}>
                    <Pencil size={15} />
                  </button>

                  <button
                    className="delete-btn"
                    className="delete-project-btn"
                    onClick={() => onRequestDeleteProject(project)}
                  >
                    <Trash2 size={15} />
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}