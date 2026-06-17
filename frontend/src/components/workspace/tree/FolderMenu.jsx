export default function FolderMenu({ folder }) {
  const isSystemFolder = folder.type === "system_folder";

  return (
    <div className="tree-menu">
      <button onClick={() => console.log("download folder", folder.id)}>
        Download
      </button>

      {!isSystemFolder && (
        <>
          <button onClick={() => console.log("rename folder", folder.id)}>
            Rename
          </button>

          <button onClick={() => console.log("copy folder", folder.id)}>
            Copy
          </button>

          <button onClick={() => console.log("move folder", folder.id)}>
            Move
          </button>

          <button onClick={() => console.log("delete folder", folder.id)}>
            Delete
          </button>
        </>
      )}
    </div>
  );
}