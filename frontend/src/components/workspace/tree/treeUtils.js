export const createInitialTree = () => [
  {
    id: "original_datasets",
    name: "Original Datasets",
    type: "system_folder",
    children: [],
    files: [],
  },
  {
    id: "outputs",
    name: "Outputs",
    type: "system_folder",
    children: [],
    files: [],
  },
];

export const addFolderToTree = (nodes, parentId, newFolder) => {
  if (parentId === "project_root") {
    return [...nodes, newFolder];
  }

  return nodes.map((node) => {
    if (node.id === parentId) {
      return {
        ...node,
        children: [...(node.children || []), newFolder],
      };
    }

    return {
      ...node,
      children: addFolderToTree(node.children || [], parentId, newFolder),
    };
  });
};

export const findNodeName = (nodes, nodeId) => {
  for (const node of nodes) {
    if (node.id === nodeId) return node.name;

    const result = findNodeName(node.children || [], nodeId);
    if (result) return result;
  }

  return null;
};

export const addFilesToNode = (nodes, nodeId, files) =>
  nodes.map((node) => {
    if (node.id === nodeId) {
      return {
        ...node,
        files: [...(node.files || []), ...files],
      };
    }

    return {
      ...node,
      children: addFilesToNode(node.children || [], nodeId, files),
    };
  });

export const renameNode = (nodes, nodeId, newName) =>
  nodes.map((node) => {
    if (node.id === nodeId) {
      return {
        ...node,
        name: newName,
      };
    }

    return {
      ...node,
      children: renameNode(node.children || [], nodeId, newName),
    };
  });

export const deleteNode = (nodes, nodeId) =>
  nodes
    .filter((node) => node.id !== nodeId)
    .map((node) => ({
      ...node,
      children: deleteNode(node.children || [], nodeId),
    }));

export const getAllFolders = (nodes, folders = []) => {
  for (const node of nodes) {
    folders.push({
      id: node.id,
      name: node.name,
    });

    getAllFolders(node.children || [], folders);
  }

  return folders;
};

export const findNode = (nodes, nodeId) => {
  for (const node of nodes) {
    if (node.id === nodeId) return node;

    const found = findNode(node.children || [], nodeId);

    if (found) return found;
  }

  return null;
};

export const renameFileInTree = (nodes, fileId, newName) =>
  nodes.map((node) => ({
    ...node,
    files: (node.files || []).map((file) =>
      file.id === fileId ? { ...file, name: newName } : file
    ),
    children: renameFileInTree(node.children || [], fileId, newName),
  }));

export const deleteFileFromTree = (nodes, fileId) =>
  nodes.map((node) => ({
    ...node,
    files: (node.files || []).filter((file) => file.id !== fileId),
    children: deleteFileFromTree(node.children || [], fileId),
  }));