import { BrowserRouter, Routes, Route } from "react-router-dom";

import Workspace from "./pages/Workspace";
import Documentation from "./pages/Documentation";
import Experiments from "./pages/Experiments";

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Workspace />} />
        <Route path="/workspace" element={<Workspace />} />
        <Route path="/documentation" element={<Documentation />} />
        <Route path="/experiments" element={<Experiments />} />
        <Route path="*" element={<Workspace />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
