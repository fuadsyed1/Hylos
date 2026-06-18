import { Trash2, X } from "lucide-react";

export default function DeleteItemModal({
  isOpen,
  item,
  onClose,
  onDelete,
}) {
  if (!isOpen || !item) return null;

  const handleDelete = () => {
    onDelete(item);
    onClose();
  };

  return (
    <div className="modal-overlay top-modal">
      <div className="create-project-modal">
        <div className="modal-header">
          <div className="modal-title">
            <Trash2 size={18} />
            <h2>Delete {item.kind}</h2>
          </div>

          <button className="modal-close-btn" onClick={onClose}>
            <X size={18} />
          </button>
        </div>

        <div className="modal-body">
          <p>
            Are you sure you want to delete <strong>{item.name}</strong>?
          </p>
          <p>This action cannot be undone.</p>
        </div>

        <div className="modal-footer">
          <button className="cancel-btn" onClick={onClose}>
            <X size={15} /> Cancel
          </button>

          <button className="create-btn delete-btn" onClick={handleDelete}>
            <Trash2 size={15} /> Delete
          </button>
        </div>
      </div>
    </div>
  );
}