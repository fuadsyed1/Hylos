import { useState } from "react";
const API_URL = "http://127.0.0.1:8000";
import { Folder, X, Plus } from "lucide-react";

export default function CreateProjectModal({
  isOpen,
  onClose,
  onCreateProject,
}) {
  const [projectName, setProjectName] = useState("");
  const [description, setDescription] = useState("");

  if (!isOpen) return null;

  const resetForm = () => {
    setProjectName("");
    setDescription("");
  };

  const handleClose = () => {
    resetForm();
    onClose();
  };

  const handleCreate = async () => {
    const name = projectName.trim();

    if (!name) return;

    const userId = localStorage.getItem("user_id");

    if (!userId) {
      alert("No user logged in");
      return;
    }

    const response = await fetch(`${API_URL}/projects`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        user_id: Number(userId),
        name,
      }),
    });

    const data = await response.json();

    if (!data.success) {
      alert("Failed to create project");
      return;
    }

    onCreateProject(data.project);

    resetForm();
  };

  return (
    <div className="modal-overlay">
      <div className="create-project-modal">
        <div className="modal-header">
          <div className="modal-title">
            <span>
              <Folder size={18} />
            </span>
            <h2>Create New Project</h2>
          </div>

          <button className="modal-close-btn" onClick={handleClose}>
            <X size={18} />
          </button>
        </div>

        <div className="modal-body">
          <label>
            Project Name <span>REQUIRED</span>
          </label>
          <input
            value={projectName}
            onChange={(event) => setProjectName(event.target.value)}
            placeholder="My project"
          />

          <label>
            Description <em>OPTIONAL</em>
          </label>
          <textarea
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            placeholder="What is this project about?"
          />
        </div>

        <div className="modal-footer">
          <button className="cancel-btn" onClick={handleClose}>
            <X size={15} /> Cancel
          </button>

          <button className="create-btn" onClick={handleCreate}>
            <Plus size={15} /> Create project
          </button>
        </div>
      </div>
    </div>
  );
}