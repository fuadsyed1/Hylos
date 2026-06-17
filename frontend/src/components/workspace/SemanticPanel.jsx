export default function SemanticPanel() {
  return (
    <div className="workspace-panel">
      <h2>Semantic IR</h2>

      <pre className="code-box">{`{
  "target": "material",
  "subject_to": ["stability"],
  "prefer": ["high_bandgap"],
  "avoid": ["toxicity"],
  "return": "candidate_materials"
}`}</pre>
    </div>
  );
}