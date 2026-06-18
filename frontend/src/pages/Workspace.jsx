import { useRef, useState } from "react";
import { Menu } from "lucide-react";
import CreateProjectModal from "../components/workspace/CreateProjectModal";
import EditProjectModal from "../components/workspace/EditProjectModal";
import DeleteProjectModal from "../components/workspace/DeleteProjectModal";
import ProjectsModal from "../components/workspace/ProjectsModal";
import WorkspaceSidebar from "../components/workspace/WorkspaceSidebar";
import WorkspaceHome from "../components/workspace/WorkspaceHome";
import DatasetsView from "../components/workspace/DatasetsView";
import OutputsView from "../components/workspace/OutputsView";
import ProjectInfoModal from "../components/workspace/ProjectInfoModal";
import HylosInputPanel from "../components/workspace/HylosInputPanel";
import RenameItemModal from "../components/workspace/RenameItemModal";
import DeleteItemModal from "../components/workspace/DeleteItemModal";
import { renameNode, deleteNode } from "../components/workspace/tree/treeUtils";
import {
  createInitialTree,
  addFolderToTree,
  findNodeName,
  addFilesToNode,
} from "../components/workspace/tree/treeUtils";

export default function Workspace() {
  const datasetInputRef = useRef(null);

  const [showCreateProjectModal, setShowCreateProjectModal] = useState(false);
  const [showEditProjectModal, setShowEditProjectModal] = useState(false);
  const [showProjectsModal, setShowProjectsModal] = useState(false);

  const [projects, setProjects] = useState([]);
  const [selectedProject, setSelectedProject] = useState(null);
  const [projectToEdit, setProjectToEdit] = useState(null);
  const [selectedDirectory, setSelectedDirectory] = useState("none");

  const [datasetsByProject, setDatasetsByProject] = useState({});
  const [outputsByProject, setOutputsByProject] = useState({});
  const [projectTreeByProject, setProjectTreeByProject] = useState({});

  const [showDeleteProjectModal, setShowDeleteProjectModal] = useState(false);
  const [projectToDelete, setProjectToDelete] = useState(null);

  const [showProjectInfoModal, setShowProjectInfoModal] = useState(false);
  const [projectToView, setProjectToView] = useState(null);

  const [renameItem, setRenameItem] = useState(null);
  const [deleteItem, setDeleteItem] = useState(null);

  const currentTree = selectedProject
    ? projectTreeByProject[selectedProject.id] || []
    : [];

  const currentDatasets = selectedProject
    ? datasetsByProject[selectedProject.id] || []
    : [];

  const currentOutputs = selectedProject
    ? outputsByProject[selectedProject.id] || []
    : [];

  const handleCreateProject = (project) => {
    setProjects((previous) => [...previous, project]);

    setProjectTreeByProject((previous) => ({
      ...previous,
      [project.id]: createInitialTree(),
    }));

    setSelectedProject(project);
    setSelectedDirectory("project_root");
    setShowCreateProjectModal(false);
  };

  const handleProjectSelect = (project) => {
    setSelectedProject(project);
    setSelectedDirectory("project_root");
    setShowProjectsModal(false);
  };

  const handleOpenEditProject = (project) => {
    setProjectToEdit(project);
    setShowEditProjectModal(true);
  };

  const handleOpenDeleteProject = (project) => {
    setProjectToDelete(project);
    setShowDeleteProjectModal(true);
  };

  const handleShowProjectInfo = (project) => {
    setProjectToView(project);
    setShowProjectInfoModal(true);
  };

  const handleToggleFavoriteProject = (projectId) => {
    setProjects((previous) =>
      previous.map((project) =>
        project.id === projectId
          ? { ...project, favorite: !project.favorite }
          : project
      )
    );

    setSelectedProject((previous) =>
      previous && previous.id === projectId
        ? { ...previous, favorite: !previous.favorite }
        : previous
    );
  };

  const handleSaveProject = (projectId, updates) => {
    setProjects((previous) =>
      previous.map((project) =>
        project.id === projectId ? { ...project, ...updates } : project
      )
    );

    setSelectedProject((previous) =>
      previous && previous.id === projectId
        ? { ...previous, ...updates }
        : previous
    );
  };

  const handleOpenRenameFolder = (folder) => {
    setRenameItem({ ...folder, kind: "Folder" });
  };

  const handleOpenDeleteFolder = (folder) => {
    setDeleteItem({ ...folder, kind: "Folder" });
  };

  const handleRenameItem = (item, newName) => {
    if (!selectedProject) return;

    setProjectTreeByProject((previous) => ({
      ...previous,
      [selectedProject.id]: renameNode(
        previous[selectedProject.id] || [],
        item.id,
        newName
      ),
    }));
  };

  const handleDeleteItem = (item) => {
    if (!selectedProject) return;

    setProjectTreeByProject((previous) => ({
      ...previous,
      [selectedProject.id]: deleteNode(
        previous[selectedProject.id] || [],
        item.id
      ),
    }));

    if (selectedDirectory === item.id) {
      setSelectedDirectory("project_root");
    }
  };

  const handleCreateFolder = (folderName, parentDirectoryId) => {
    if (!selectedProject) return;

    const name = folderName.trim();
    if (!name) return;

    const newFolder = {
      id: `folder_${Date.now()}`,
      name,
      type: "folder",
      children: [],
      files: [],
    };

    const parentId =
      !parentDirectoryId || parentDirectoryId === "none"
        ? "project_root"
        : parentDirectoryId;

    setProjectTreeByProject((previous) => ({
      ...previous,
      [selectedProject.id]: addFolderToTree(
        previous[selectedProject.id] || [],
        parentId,
        newFolder
      ),
    }));

    setSelectedDirectory(newFolder.id);
  };

  const handleUploadDatasets = (files) => {
    if (!selectedProject) return;

    const uploadedDatasets = files.map((file) => ({
      id: `${selectedProject.id}-${file.name}-${Date.now()}`,
      name: file.name,
      size: file.size,
      type: file.type || "Unknown",
      file,
    }));

    setDatasetsByProject((previous) => ({
      ...previous,
      [selectedProject.id]: [
        ...(previous[selectedProject.id] || []),
        ...uploadedDatasets,
      ],
    }));

    setProjectTreeByProject((previous) => ({
      ...previous,
      [selectedProject.id]: addFilesToNode(
        previous[selectedProject.id] || [],
        "original_datasets",
        uploadedDatasets
      ),
    }));

    setSelectedDirectory("original_datasets");
  };

  const handleDatasetInputChange = (event) => {
    const files = Array.from(event.target.files);
    if (files.length === 0) return;

    handleUploadDatasets(files);
    event.target.value = "";
  };

  const handleBottomUpload = () => {
    if (!selectedProject) return;
    datasetInputRef.current.click();
  };

  const selectedDirectoryLabel = () => {
    if (!selectedProject) return "Project Files";
    if (selectedDirectory === "project_root") return selectedProject.name;

    return findNodeName(currentTree, selectedDirectory) || "Project Files";
  };

  const handleDeleteProject = (projectId) => {
    setProjects((previous) =>
      previous.filter((project) => project.id !== projectId)
    );

    setProjectTreeByProject((previous) => {
      const updated = { ...previous };
      delete updated[projectId];
      return updated;
    });

    setDatasetsByProject((previous) => {
      const updated = { ...previous };
      delete updated[projectId];
      return updated;
    });

    setOutputsByProject((previous) => {
      const updated = { ...previous };
      delete updated[projectId];
      return updated;
    });

    setSelectedProject(null);
    setSelectedDirectory("none");
  };

  return (
    <>
      <div className="matflow-shell">
        <input
          ref={datasetInputRef}
          type="file"
          multiple
          hidden
          onChange={handleDatasetInputChange}
        />

        <header className="matflow-topbar">
          <div className="topbar-left">
            <Menu size={22} />
            <div className="mini-logo">Hylos</div>
          </div>

          <div className="user-circle">SA</div>
        </header>

        <div className="matflow-body">
          <WorkspaceSidebar
            selectedProject={selectedProject}
            selectedDirectory={selectedDirectory}
            selectedDirectoryLabel={selectedDirectoryLabel()}
            onDirectorySelect={setSelectedDirectory}
            onOpenProjects={() => setShowProjectsModal(true)}
            onCreateProject={() => setShowCreateProjectModal(true)}
            onCreateFolder={handleCreateFolder}
            onUploadDatasets={handleUploadDatasets}
            onBottomUpload={handleBottomUpload}
            onEditProject={handleOpenEditProject}
            onRequestDeleteProject={handleOpenDeleteProject}
            projectTree={currentTree}
            datasets={currentDatasets}
            outputs={currentOutputs}
            onRenameFolder={handleOpenRenameFolder}
            onDeleteFolder={handleOpenDeleteFolder}
          />

          <main className="matflow-main">
            <div className="workspace-title-bar">
              <span>{selectedDirectoryLabel()}</span>
            </div>

            {!selectedProject && (
              <WorkspaceHome
                onCreateProject={() => setShowCreateProjectModal(true)}
                onOpenProjects={() => setShowProjectsModal(true)}
              />
            )}

            {selectedProject && selectedDirectory === "original_datasets" && (
              <DatasetsView
                datasets={currentDatasets}
                onUpload={() => datasetInputRef.current.click()}
              />
            )}

            {selectedProject && selectedDirectory === "outputs" && (
              <OutputsView outputs={currentOutputs} />
            )}

            {selectedProject && selectedDirectory === "project_root" && (
              <HylosInputPanel />
            )}
          </main>
        </div>

        <button className="floating-btn">H</button>
      </div>

      <CreateProjectModal
        isOpen={showCreateProjectModal}
        onClose={() => setShowCreateProjectModal(false)}
        onCreateProject={handleCreateProject}
      />

      <EditProjectModal
        isOpen={showEditProjectModal}
        project={projectToEdit}
        onClose={() => {
          setShowEditProjectModal(false);
          setProjectToEdit(null);
        }}
        onSaveProject={handleSaveProject}
      />

      <DeleteProjectModal
        isOpen={showDeleteProjectModal}
        project={projectToDelete}
        onClose={() => {
          setShowDeleteProjectModal(false);
          setProjectToDelete(null);
        }}
        onConfirmDelete={handleDeleteProject}
      />

      <ProjectsModal
        isOpen={showProjectsModal}
        onClose={() => setShowProjectsModal(false)}
        projects={projects}
        onShowProjectInfo={handleShowProjectInfo}
        onEditProject={handleOpenEditProject}
        onRequestDeleteProject={handleOpenDeleteProject}
        onToggleFavoriteProject={handleToggleFavoriteProject}
      />

      <ProjectInfoModal
        isOpen={showProjectInfoModal}
        project={projectToView}
        onClose={() => {
          setShowProjectInfoModal(false);
          setProjectToView(null);
        }}
      />

      <RenameItemModal
        isOpen={Boolean(renameItem)}
        item={renameItem}
        onClose={() => setRenameItem(null)}
        onRename={handleRenameItem}
      />

      <DeleteItemModal
        isOpen={Boolean(deleteItem)}
        item={deleteItem}
        onClose={() => setDeleteItem(null)}
        onDelete={handleDeleteItem}
      />
    </>
  );
}