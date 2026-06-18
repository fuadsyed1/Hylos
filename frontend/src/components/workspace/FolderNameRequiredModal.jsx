import { Folder, X } from "lucide-react";

export default function FolderNameRequiredModal({
  isOpen,
  onClose,
}) {
  if (!isOpen) return null;

  return (
    <div className="modal-overlay">
      <div className="create-project-modal">
        <div className="modal-header">
          <div className="modal-title">
            <Folder size={18} />
            <h2>Folder Name Required</h2>
          </div>

          <button className="modal-close-btn" onClick={onClose}>
            <X size={18} />
          </button>
        </div>

        <div className="modal-body">
          <p>Please enter a folder name before creating a folder.</p>
        </div>

        <div className="modal-footer">
          <button className="create-btn" onClick={onClose}>
            OK
          </button>
        </div>
      </div>
    </div>
  );
}