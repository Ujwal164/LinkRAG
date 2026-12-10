import { useCallback, useEffect, useState } from "react";
import { Route, Routes } from "react-router-dom";

import { api } from "./api.js";
import Header from "./components/Header.jsx";
import Ask from "./pages/Ask.jsx";
import Compare from "./pages/Compare.jsx";
import Graph from "./pages/Graph.jsx";
import Library from "./pages/Library.jsx";
import NotFound from "./pages/NotFound.jsx";

export default function App() {
  const [usage, setUsage] = useState(null);

  const refreshUsage = useCallback(() => {
    api.usage().then(setUsage).catch(() => setUsage(null));
  }, []);

  useEffect(() => {
    refreshUsage();
  }, [refreshUsage]);

  return (
    <div className="app">
      <Header usage={usage} />
      <main className="main">
        <Routes>
          <Route path="/" element={<Library demo={usage?.demo} maxMb={usage?.max_upload_mb ?? 100} />} />
          <Route path="/doc/:id/ask" element={<Ask onAnswered={refreshUsage} />} />
          <Route path="/doc/:id/compare" element={<Compare onAnswered={refreshUsage} />} />
          <Route path="/doc/:id/graph" element={<Graph />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </main>
      <footer className="footer">
        LinkRAG · RAG + Open Knowledge Format links · free models via OpenRouter
      </footer>
    </div>
  );
}
