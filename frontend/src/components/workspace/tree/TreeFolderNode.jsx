import { useState } from "react";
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
}) {
  const [showMenu, setShowMenu] = useState(false);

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

        <div className="tree-menu-wrapper">
          <button
            className="more-btn"
            onClick={(event) => {
              event.stopPropagation();
              setShowMenu((previous) => !previous);
            }}
          >
            <MoreVertical size={15} />
          </button>

          {showMenu && <FolderMenu folder={folder} />}
        </div>
      </div>

      {isOpen &&
        folder.files?.map((file) => <TreeFileNode key={file.id} file={file} />)}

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
          />
        ))}
    </div>
  );
}