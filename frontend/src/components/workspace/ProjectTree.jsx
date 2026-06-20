import { useRef, useState } from "react";
import ProjectRootRow from "./tree/ProjectRootRow";
import TreeFolderNode from "./tree/TreeFolderNode";

export default function ProjectTree({
  selectedProject,
  selectedDirectory,
  onDirectorySelect,
  onUploadDatasets,
  onEditProject,
  onRequestDeleteProject,
  onRenameFolder,
  onDeleteFolder,
  onRenameFile,
  onDeleteFile,
  projectTree = [],
}) {
  const fileInputRef = useRef(null);
  const [openFolders, setOpenFolders] = useState({});

  if (!selectedProject) {
    return (
      <div className="project-tree-view">
        <div className="project-empty-state">Select or create a project.</div>
      </div>
    );
  }

  const handleUploadClick = (event) => {
    event.stopPropagation();
    fileInputRef.current.click();
  };

  const handleFileChange = (event) => {
    const files = Array.from(event.target.files);
    if (files.length === 0) return;

    onUploadDatasets(files);
    event.target.value = "";
  };

  const handleToggleFolder = (folderId, event) => {
    event.stopPropagation();

    setOpenFolders((previous) => ({
      ...previous,
      [folderId]: previous[folderId] === false,
    }));
  };

  return (
    <div className="project-tree-view">
      <input
        ref={fileInputRef}
        type="file"
        multiple
        hidden
        onChange={handleFileChange}
      />

      <ProjectRootRow
        selectedProject={selectedProject}
        selectedDirectory={selectedDirectory}
        onDirectorySelect={onDirectorySelect}
        onUploadClick={handleUploadClick}
        onEditProject={onEditProject}
        onRequestDeleteProject={onRequestDeleteProject}
      />

      {projectTree.map((folder) => (
        <TreeFolderNode
          key={folder.id}
          folder={folder}
          selectedDirectory={selectedDirectory}
          openFolders={openFolders}
          onToggleFolder={handleToggleFolder}
          onDirectorySelect={onDirectorySelect}
          onRenameFolder={onRenameFolder}
          onDeleteFolder={onDeleteFolder}
          onRenameFile={onRenameFile}
          onDeleteFile={onDeleteFile}
        />
      ))}
    </div>
  );
}