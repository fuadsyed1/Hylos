import { useState } from "react";
import { Folder, Plus, Upload } from "lucide-react";
import ProjectTree from "./ProjectTree";

export default function WorkspaceSidebar({
  selectedProject,
  selectedDirectory,
  selectedDirectoryLabel,
  onDirectorySelect,
  onOpenProjects,
  onCreateProject,
  onCreateFolder,
  onUploadDatasets,
  onRenameProject,
  onDeleteProject,
  onBottomUpload,
  projectTree,
}) {
  const [folderName, setFolderName] = useState("");

  const handleCreateFolder = () => {
    if (!selectedProject) return;
    if (!folderName.trim()) return;

    onCreateFolder(folderName, selectedDirectory);
    setFolderName("");
  };

  return (
    <aside className="matflow-sidebar">
      <div className="sidebar-top-actions">
        <button className="projects-btn" onClick={onOpenProjects}>
          <Folder size={16} /> Projects
        </button>

        <button className="new-project-btn" onClick={onCreateProject}>
          <Plus size={16} /> New
        </button>
      </div>

      <ProjectTree
        selectedProject={selectedProject}
        selectedDirectory={selectedDirectory}
        onDirectorySelect={onDirectorySelect}
        onUploadDatasets={onUploadDatasets}
        onRenameProject={onRenameProject}
        onDeleteProject={onDeleteProject}
        projectTree={projectTree}
      />

      <div className="selected-directory">
        <div className="selected-row">
          <p>SELECTED DIRECTORY</p>
          <span>{selectedDirectoryLabel}</span>
        </div>

        <div className="bottom-tools">
          <input
            value={folderName}
            onChange={(event) => setFolderName(event.target.value)}
            placeholder="New folder..."
          />

          <button onClick={handleCreateFolder}>
            <Folder size={15} />
          </button>

          <button onClick={onBottomUpload}>
            <Upload size={15} />
          </button>
        </div>
      </div>
    </aside>
  );
}