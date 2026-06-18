import { X } from "lucide-react";

export default function ProjectInfoModal({ isOpen, project, onClose }) {
  if (!isOpen || !project) return null;

  return (
    <div className="modal-overlay top-modal">
      <div className="create-project-modal">
        <div className="modal-header">
          <div className="modal-title">
            <h2>Project Info</h2>
          </div>

          <button className="modal-close-btn" onClick={onClose}>
            <X size={18} />
          </button>
        </div>

        <div className="modal-body">
          <label>NAME</label>
          <p><strong>{project.name}</strong></p>

          <label>DESCRIPTION</label>
          <p>{project.description || "No description provided."}</p>
        </div>

        <div className="modal-footer">
          <button className="create-btn" onClick={onClose}>
            Close
          </button>
        </div>
      </div>
    </div>
  );
}