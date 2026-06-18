import { useEffect, useState } from "react";
import { Folder, X, Save } from "lucide-react";

export default function EditProjectModal({
  isOpen,
  project,
  onClose,
  onSaveProject,
}) {
  const [projectName, setProjectName] = useState("");
  const [description, setDescription] = useState("");

  useEffect(() => {
    if (!project) return;

    setProjectName(project.name || "");
    setDescription(project.description || "");
  }, [project]);

  if (!isOpen || !project) return null;

  const handleClose = () => {
    onClose();
  };

  const handleSave = () => {
    const name = projectName.trim();

    if (!name) return;

    onSaveProject(project.id, {
      name,
      description: description.trim(),
    });

    onClose();
  };

  return (
    <div className="modal-overlay top-modal">
      <div className="create-project-modal">
        <div className="modal-header">
          <div className="modal-title">
            <span>
              <Folder size={18} />
            </span>
            <h2>Edit Project</h2>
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

          <button className="create-btn" onClick={handleSave}>
            <Save size={15} /> Save Changes
          </button>
        </div>
      </div>
    </div>
  );
}