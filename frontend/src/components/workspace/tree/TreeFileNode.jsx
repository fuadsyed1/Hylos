import { useState } from "react";
import { FileText, MoreVertical } from "lucide-react";
import FileMenu from "./FileMenu";

export default function TreeFileNode({ file }) {
  const [showMenu, setShowMenu] = useState(false);

  return (
    <div className="tree-file-row">
      <div className="tree-file-left">
        <FileText size={14} />
        <span>{file.name}</span>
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

        {showMenu && <FileMenu file={file} />}
      </div>
    </div>
  );
}