import { useEffect, useRef, useState } from "react";
import { FileText, MoreVertical } from "lucide-react";
import FileMenu from "./FileMenu";

export default function TreeFileNode({ file, level = 2, onRenameFile, onDeleteFile }) {
  const [showMenu, setShowMenu] = useState(false);
  const menuRef = useRef(null);

  useEffect(() => {
    const handleClickOutside = (event) => {
      if (menuRef.current && !menuRef.current.contains(event.target)) {
        setShowMenu(false);
      }
    };

    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  return (
    <div className={`tree-file-node level-${level}`}>
      <FileText size={15} />
      <span>{file.name}</span>

      <div className="tree-menu-wrapper" ref={menuRef}>
        <button
          className="tree-icon-button"
          onClick={(event) => {
            event.stopPropagation();
            setShowMenu((previous) => !previous);
          }}
        >
          <MoreVertical size={15} />
        </button>

        {showMenu && (
          <FileMenu
            file={file}
            onRename={(selectedFile) => {
              setShowMenu(false);
              onRenameFile(selectedFile);
            }}
            onDelete={(selectedFile) => {
              setShowMenu(false);
              onDeleteFile(selectedFile);
            }}
          />
        )}
      </div>
    </div>
  );
}