import MainLayout from "../components/layout/MainLayout";

export default function Home() {
  return (
    <MainLayout>
      <section className="hero">
        <div className="hero-content">
          <p className="eyebrow">Natural Language Interface for Hylos</p>

          <h1>
            A complete platform for inverse materials design through semantic
            query translation.
          </h1>

          <p className="hero-text">
            Hylos transforms natural language research questions into structured
            semantic representations for materials discovery, validation, and
            design workflows.
          </p>

          <div className="hero-actions">
            <a href="/workspace" className="primary-btn">
              Launch Workspace
            </a>
            <a href="/documentation" className="secondary-btn">
              View Documentation
            </a>
          </div>
        </div>

        <div className="hero-panel">
          <div className="panel-header">Hylos Semantic Pipeline</div>
          <div className="pipeline-step">Natural Language Query</div>
          <div className="pipeline-arrow">↓</div>
          <div className="pipeline-step">Semantic IR Extraction</div>
          <div className="pipeline-arrow">↓</div>
          <div className="pipeline-step">Hylos Clause Generation</div>
          <div className="pipeline-arrow">↓</div>
          <div className="pipeline-step">Material Design Output</div>
        </div>
      </section>
    </MainLayout>
  );
}
