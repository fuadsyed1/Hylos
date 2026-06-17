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