import { useState } from "react";
import { Folder, Plus, Upload } from "lucide-react";
import ProjectTree from "./ProjectTree";
import FolderNameRequiredModal from "./FolderNameRequiredModal";

export default function WorkspaceSidebar({
  selectedProject,
  selectedDirectory,
  selectedDirectoryLabel,
  onDirectorySelect,
  onOpenProjects,
  onCreateProject,
  onCreateFolder,
  onUploadDatasets,
  onEditProject,
  onRequestDeleteProject,
  onBottomUpload,
  projectTree,
  onRenameFolder,
  onDeleteFolder,
  onRenameFile,
  onDeleteFile,
}) {
  const [folderName, setFolderName] = useState("");
  const [showFolderErrorModal, setShowFolderErrorModal] = useState(false);

  const handleCreateFolder = () => {
    if (!folderName.trim()) {
      setShowFolderErrorModal(true);
      return;
    }
    if (!selectedProject) return;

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
        onEditProject={onEditProject}
        onRequestDeleteProject={onRequestDeleteProject}
        onRenameFolder={onRenameFolder}
        onDeleteFolder={onDeleteFolder}
        projectTree={projectTree}
        onRenameFile={onRenameFile}
        onDeleteFile={onDeleteFile}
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

      <FolderNameRequiredModal
        isOpen={showFolderErrorModal}
        onClose={() => setShowFolderErrorModal(false)}
      />
    </aside>
  );
}