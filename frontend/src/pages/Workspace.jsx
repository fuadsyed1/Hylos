import { useRef, useState } from "react";
import { Menu } from "lucide-react";
import CreateProjectModal from "../components/workspace/CreateProjectModal";
import ProjectsModal from "../components/workspace/ProjectsModal";
import WorkspaceSidebar from "../components/workspace/WorkspaceSidebar";
import WorkspaceHome from "../components/workspace/WorkspaceHome";
import DatasetsView from "../components/workspace/DatasetsView";
import OutputsView from "../components/workspace/OutputsView";
import HylosInputPanel from "../components/workspace/HylosInputPanel";
import {
  createInitialTree,
  addFolderToTree,
  findNodeName,
  addFilesToNode,
} from "../components/workspace/tree/treeUtils";

export default function Workspace() {
  const datasetInputRef = useRef(null);

  const [showCreateProjectModal, setShowCreateProjectModal] = useState(false);
  const [showProjectsModal, setShowProjectsModal] = useState(false);
  const [projects, setProjects] = useState([]);
  const [selectedProject, setSelectedProject] = useState(null);
  const [selectedDirectory, setSelectedDirectory] = useState("none");
  const [datasetsByProject, setDatasetsByProject] = useState({});
  const [outputsByProject, setOutputsByProject] = useState({});
  const [projectTreeByProject, setProjectTreeByProject] = useState({});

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

  const handleRenameProject = (projectId, newName) => {
  setProjects((previous) =>
    previous.map((project) =>
      project.id === projectId ? { ...project, name: newName } : project
    )
  );

  setSelectedProject((previous) =>
    previous && previous.id === projectId
      ? { ...previous, name: newName }
      : previous
  );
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
            onRenameProject={handleRenameProject}
            onDeleteProject={handleDeleteProject}
            projectTree={currentTree}
            datasets={currentDatasets}
            outputs={currentOutputs}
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

      <ProjectsModal
        isOpen={showProjectsModal}
        onClose={() => setShowProjectsModal(false)}
        projects={projects}
        onSelectProject={handleProjectSelect}
      />
    </>
  );
}