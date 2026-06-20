import { useEffect, useState } from "react";
import { Pencil, X, Save } from "lucide-react";

export default function RenameItemModal({
  isOpen,
  item,
  onClose,
  onRename,
}) {
  const [name, setName] = useState("");

  useEffect(() => {
    if (!item) return;

    setName(item.displayName || item.name || "");
  }, [item]);

  if (!isOpen || !item) return null;

  const handleSave = () => {
    const cleanName = name.trim();
    if (!cleanName) return;

    onRename(item, cleanName);
    onClose();
  };

  return (
    <div className="modal-overlay top-modal">
      <div className="create-project-modal">
        <div className="modal-header">
          <div className="modal-title">
            <Pencil size={18} />
            <h2>Rename {item.kind}</h2>
          </div>

          <button className="modal-close-btn" onClick={onClose}>
            <X size={18} />
          </button>
        </div>

        <div className="modal-body">
          <label>Name</label>
          <input
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="Enter name"
          />
        </div>

        <div className="modal-footer">
          <button className="cancel-btn" onClick={onClose}>
            <X size={15} /> Cancel
          </button>

          <button className="create-btn" onClick={handleSave}>
            <Save size={15} /> Save
          </button>
        </div>
      </div>
    </div>
  );
}