export default function FileMenu({ file, onRename, onDelete }) {
  return (
    <div className="tree-menu">
      <button onClick={() => onRename(file)}>Rename</button>
      <button onClick={() => console.log("download file", file.id)}>
        Download
      </button>
      <button onClick={() => console.log("copy file", file.id)}>Copy</button>
      <button onClick={() => console.log("move file", file.id)}>Move</button>
      <button className="danger" onClick={() => onDelete(file)}>
        Delete
      </button>
    </div>
  );
}