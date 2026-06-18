import { Folder, Upload, Pencil, Trash2 } from "lucide-react";

export default function ProjectRootRow({
  selectedProject,
  selectedDirectory,
  onDirectorySelect,
  onUploadClick,
  onEditProject,
  onRequestDeleteProject,
}) {
  const isSelected = selectedDirectory === "project_root";

  return (
    <div
      className={isSelected ? "project-row project-selected" : "project-row"}
      onClick={() => onDirectorySelect("project_root")}
    >
      <div className="project-row-left">
        <Folder size={15} />
        <span>{selectedProject.name}</span>
      </div>

      <div className="project-actions">
        <button onClick={onUploadClick}>
          <Upload size={14} />
        </button>

        <button
          onClick={(event) => {
            event.stopPropagation();
            onEditProject(selectedProject);
          }}
        >
          <Pencil size={14} />
        </button>

        <button
          className="delete-btn"
          onClick={(event) => {
            event.stopPropagation();
            onRequestDeleteProject(selectedProject);
          }}
        >
          <Trash2 size={14} />
        </button>
      </div>
    </div>
  );
}