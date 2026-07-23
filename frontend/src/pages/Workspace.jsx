import { useEffect, useRef, useState } from "react";
import { Menu } from "lucide-react";
import { API_BASE_URL } from "../api";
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
  renameFileInTree,
  deleteFileFromTree,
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
  const [datasetLoadingByProject, setDatasetLoadingByProject] = useState({});
  const [outputsByProject, setOutputsByProject] = useState({});
  const [outputErrorsByProject, setOutputErrorsByProject] = useState({});
  const [projectTreeByProject, setProjectTreeByProject] = useState({});

  const [showDeleteProjectModal, setShowDeleteProjectModal] = useState(false);
  const [projectToDelete, setProjectToDelete] = useState(null);

  const [showProjectInfoModal, setShowProjectInfoModal] = useState(false);
  const [projectToView, setProjectToView] = useState(null);

  const [renameItem, setRenameItem] = useState(null);
  const [deleteItem, setDeleteItem] = useState(null);

  const [itemToRename, setItemToRename] = useState(null);
  const [itemToDelete, setItemToDelete] = useState(null);

  useEffect(() => {
    fetch(`${API_BASE_URL}/projects`)
      .then((response) => response.json())
      .then((data) => {
        if (!data.success) return;

        setProjects(data.projects || []);
      })
      .catch((error) => {
        console.error(error);
      });
  }, []);

  const currentTree = selectedProject
    ? projectTreeByProject[selectedProject.id] || []
    : [];

  const currentDatasets = selectedProject
    ? datasetsByProject[selectedProject.id] || []
    : [];

  const currentDatasetLoading = selectedProject
    ? Boolean(datasetLoadingByProject[selectedProject.id])
    : false;

  const currentOutputs = selectedProject
    ? outputsByProject[selectedProject.id] || []
    : [];

  const currentOutputError = selectedProject
    ? outputErrorsByProject[selectedProject.id] || ""
    : "";

  const handleCreateProject = (project) => {
    setProjects((previous) => [...previous, project]);

    setProjectTreeByProject((previous) => ({
      ...previous,
      [project.id]: createInitialTree(),
    }));
    setDatasetLoadingByProject((previous) => ({
      ...previous,
      [project.id]: false,
    }));

    setSelectedProject(project);
    setSelectedDirectory("project_root");
    setShowCreateProjectModal(false);
  };

  const handleProjectSelect = async (project) => {
    setSelectedProject(project);
    setSelectedDirectory("project_root");
    setDatasetLoadingByProject((previous) => ({
      ...previous,
      [project.id]: true,
    }));

    const [datasetData, outputData] = await Promise.all([
      fetch(`${API_BASE_URL}/datasets/${project.id}`)
        .then((response) => response.json())
        .catch(() => ({
          success: false,
          error: "Network failure while loading datasets.",
        })),
      fetch(`${API_BASE_URL}/outputs/${project.id}`)
        .then((response) => response.json())
        .catch(() => ({
          success: false,
          error: "Network failure while loading saved outputs.",
        })),
    ]);

    const datasets = datasetData.success ? datasetData.datasets || [] : [];
    const outputs = outputData.success ? outputData.outputs || [] : [];

    setDatasetsByProject((previous) => ({
      ...previous,
      [project.id]: datasets,
    }));
    setDatasetLoadingByProject((previous) => ({
      ...previous,
      [project.id]: false,
    }));

    setOutputsByProject((previous) => ({
      ...previous,
      [project.id]: outputs,
    }));
    setOutputErrorsByProject((previous) => ({
      ...previous,
      [project.id]: outputData.success
        ? ""
        : outputData.error || "Could not load saved outputs.",
    }));

    setProjectTreeByProject((previous) => ({
      ...previous,
      [project.id]: addFilesToNode(
        createInitialTree(),
        "original_datasets",
        datasets
      ),
    }));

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

    if (item.kind === "file") {
      setProjectTreeByProject((previous) => ({
        ...previous,
        [selectedProject.id]: renameFileInTree(
          previous[selectedProject.id] || [],
          item.id,
          `${newName}${item.extension || ""}`
        ),
      }));

      setItemToRename(null);
      return;
    }

    setProjectTreeByProject((previous) => ({
      ...previous,
      [selectedProject.id]: renameNode(
        previous[selectedProject.id] || [],
        item.id,
        newName
      ),
    }));

    setRenameItem(null);
  };

  const handleDeleteItem = (item) => {
    if (!selectedProject) return;

    if (item.kind === "file") {
      setProjectTreeByProject((previous) => ({
        ...previous,
        [selectedProject.id]: deleteFileFromTree(
          previous[selectedProject.id] || [],
          item.id
        ),
      }));

      setItemToDelete(null);
      return;
    }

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

    setDeleteItem(null);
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

  const handleRequestRenameFile = (file) => {
    const dotIndex = file.name.lastIndexOf(".");
    const hasExtension = dotIndex > 0;

    setItemToRename({
      ...file,
      kind: "file",
      displayName: hasExtension ? file.name.slice(0, dotIndex) : file.name,
      extension: hasExtension ? file.name.slice(dotIndex) : "",
    });
  };

  const handleRequestDeleteFile = (file) => {
    setItemToDelete({ ...file, kind: "file" });
  };

  const handleUploadDatasets = async (files) => {
    if (!selectedProject) return;

    const uploadedDatasets = [];

    for (const file of files) {
      const formData = new FormData();

      formData.append("project_id", selectedProject.id);
      formData.append("file", file);

      const response = await fetch(
        `${API_BASE_URL}/datasets/upload`,
        {
          method: "POST",
          body: formData,
        }
      );

      const data = await response.json();

      if (data.success) {
        uploadedDatasets.push({
          id: data.dataset.id,
          name: data.dataset.name,
          file_path: data.dataset.file_path,
        });
      }
    }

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

  const handleOutputCreated = (output) => {
    if (!selectedProject) return;

    setOutputsByProject((previous) => {
      const existing = previous[selectedProject.id] || [];
      return {
        ...previous,
        [selectedProject.id]: [
          output,
          ...existing.filter((item) => item.id !== output.id),
        ],
      };
    });
    setOutputErrorsByProject((previous) => ({
      ...previous,
      [selectedProject.id]: "",
    }));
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

          <div className="user-circle" aria-label="Development user">TU</div>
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
            onRenameFile={handleRequestRenameFile}
            onDeleteFile={handleRequestDeleteFile}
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
              <OutputsView
                outputs={currentOutputs}
                error={currentOutputError}
              />
            )}

            {selectedProject && selectedDirectory === "project_root" && (
              <HylosInputPanel
                projectId={selectedProject.id}
                datasetLoading={currentDatasetLoading}
                hasDataset={currentDatasets.length === 1}
                onOutputCreated={handleOutputCreated}
                outputs={currentOutputs}
              />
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
        onProjectSelect={handleProjectSelect}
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
        isOpen={Boolean(renameItem || itemToRename)}
        item={renameItem || itemToRename}
        onClose={() => {
          setRenameItem(null);
          setItemToRename(null);
        }}
        onRename={handleRenameItem}
      />

      <DeleteItemModal
        isOpen={Boolean(deleteItem || itemToDelete)}
        item={deleteItem || itemToDelete}
        onClose={() => {
          setDeleteItem(null);
          setItemToDelete(null);
        }}
        onDelete={handleDeleteItem}
      />
    </>
  );
}
