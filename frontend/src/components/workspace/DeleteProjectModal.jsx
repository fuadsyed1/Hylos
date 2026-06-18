import { Folder, Trash2, X } from "lucide-react";

export default function DeleteProjectModal({
  isOpen,
  project,
  onClose,
  onConfirmDelete,
}) {
  if (!isOpen || !project) return null;

  const handleDelete = () => {
    onConfirmDelete(project.id);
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
            <h2>Delete Project</h2>
          </div>

          <button className="modal-close-btn" onClick={onClose}>
            <X size={18} />
          </button>
        </div>

        <div className="modal-body">
          <p>
            Are you sure you want to delete <strong>{project.name}</strong>?
          </p>
          <p>This project, its datasets, and outputs will be removed.</p>
        </div>

        <div className="modal-footer">
          <button className="cancel-btn" onClick={onClose}>
            <X size={15} /> Cancel
          </button>

          <button className="create-btn delete-btn" onClick={handleDelete}>
            <Trash2 size={15} /> Delete Project
          </button>
        </div>
      </div>
    </div>
  );
}