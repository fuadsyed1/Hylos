import { Folder, Upload, Pencil, Trash2 } from "lucide-react";

export default function ProjectRootRow({
  selectedProject,
  selectedDirectory,
  onDirectorySelect,
  onUploadClick,
  onRenameProject,
  onDeleteProject,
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

                const newName = window.prompt(
                    "Enter new project name:",
                    selectedProject.name
                );

                if (!newName || !newName.trim()) return;

                onRenameProject(selectedProject.id, newName.trim());
            }}
        >
            <Pencil size={14} />
        </button>

        <button
            onClick={(event) => {
                event.stopPropagation();

                const confirmed = window.confirm(
                    `Delete "${selectedProject.name}"?`
                );

                if (!confirmed) return;

                onDeleteProject(selectedProject.id);
            }}
        >
            <Trash2 size={14} />
        </button>
      </div>
    </div>
  );
}