import { BrowserRouter, Routes, Route } from "react-router-dom";
import { HomePage } from "./pages/HomePage";
import { SessionPage } from "./pages/SessionPage";

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<HomePage />} />
        {/* Session view — bookmarkable URL */}
        <Route path="/:sessionId" element={<SessionPage />} />
      </Routes>
    </BrowserRouter>
  );
}
