import { useEffect, useRef, useState } from "react";
import { ChevronDown, ChevronRight, Folder, MoreVertical } from "lucide-react";
import TreeFileNode from "./TreeFileNode";
import FolderMenu from "./FolderMenu";

export default function TreeFolderNode({
  folder,
  level = 1,
  selectedDirectory,
  openFolders,
  onToggleFolder,
  onDirectorySelect,
  onRenameFolder,
  onDeleteFolder,
  onRenameFile,
  onDeleteFile,
}) {
  const [showMenu, setShowMenu] = useState(false);

  const menuRef = useRef(null);

    useEffect(() => {
      const handleClickOutside = (event) => {
        if (
          menuRef.current &&
          !menuRef.current.contains(event.target)
        ) {
          setShowMenu(false);
        }
      };

      document.addEventListener("mousedown", handleClickOutside);

      return () => {
        document.removeEventListener("mousedown", handleClickOutside);
      };
    }, []);

  const isOpen = openFolders[folder.id] !== false;
  const isSelected = selectedDirectory === folder.id;

  const folderClass = isSelected
    ? "tree-node-main tree-node-main-selected"
    : "tree-node-main";

  return (
    <div className="tree-folder-wrapper">
      <div
        className={`tree-node level-${level}`}
        onClick={() => onDirectorySelect(folder.id)}
      >
        <div className={folderClass}>
          <button
            className="tree-arrow-btn"
            onClick={(event) => onToggleFolder(folder.id, event)}
          >
            {isOpen ? <ChevronDown size={15} /> : <ChevronRight size={15} />}
          </button>

          <Folder size={15} />
          <span>{folder.name}</span>
        </div>

        <div className="tree-menu-wrapper" ref={menuRef}>
          <button
            className="more-btn"
            onClick={(event) => {
              event.stopPropagation();
              setShowMenu((previous) => !previous);
            }}
          >
            <MoreVertical size={15} />
          </button>

          {showMenu && (
            <FolderMenu 
              folder={folder} 
              onRename={onRenameFolder}
              onDelete={onDeleteFolder}
              />
            )}
        </div>
      </div>

      {isOpen &&
        folder.files?.map((file) => (
          <TreeFileNode
            key={file.id}
            file={file}
            level={level + 1}
            onRenameFile={onRenameFile}
            onDeleteFile={onDeleteFile}
          />
        ))}

      {isOpen &&
        folder.children?.map((child) => (
          <TreeFolderNode
            key={child.id}
            folder={child}
            level={level + 1}
            selectedDirectory={selectedDirectory}
            openFolders={openFolders}
            onToggleFolder={onToggleFolder}
            onDirectorySelect={onDirectorySelect}
            onRenameFolder={onRenameFolder}
            onDeleteFolder={onDeleteFolder}
          />
        ))}
    </div>
  );
}