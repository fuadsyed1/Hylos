export default function FileMenu({ file }) {
  return (
    <div className="tree-menu">
      <button onClick={() => console.log("rename file", file.id)}>
        Rename
      </button>

      <button onClick={() => console.log("download file", file.id)}>
        Download
      </button>

      <button onClick={() => console.log("copy file", file.id)}>
        Copy
      </button>

      <button onClick={() => console.log("move file", file.id)}>
        Move
      </button>

      <button onClick={() => console.log("delete file", file.id)}>
        Delete
      </button>
    </div>
  );
}