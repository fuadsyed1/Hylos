export default function HylosPanel() {
  return (
    <div className="workspace-panel">
      <h2>Generated Hylos</h2>

      <pre className="code-box">{`TARGET material

SUBJECT_TO
  stability > threshold

PREFER
  high_bandgap

AVOID
  toxicity

RETURN
  candidate_materials`}</pre>
    </div>
  );
}