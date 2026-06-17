import { Link } from "react-router-dom";

export default function Navbar() {
  return (
    <header className="site-nav">
      <div className="site-brand">
        <Link to="/">Hylos</Link>
      </div>

      <nav className="site-links">
        <Link to="/workspace">Workspace</Link>
        <Link to="/experiments">Experiments</Link>
        <Link to="/documentation">Documentation</Link>
      </nav>
    </header>
  );
}