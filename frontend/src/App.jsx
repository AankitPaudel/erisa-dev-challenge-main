import { NavLink, Route, Routes } from "react-router-dom";

import { getToken, signOut } from "./api.js";
import ClaimPage from "./pages/ClaimPage.jsx";
import DashboardPage from "./pages/DashboardPage.jsx";
import FindClaimPage from "./pages/FindClaimPage.jsx";
import ImportPage from "./pages/ImportPage.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import TodayPage from "./pages/TodayPage.jsx";

export default function App() {
  if (!getToken()) return <LoginPage />;

  return (
    <>
      <nav>
        <strong>Claims CRM</strong>
        <NavLink to="/">Today's work</NavLink>
        <NavLink to="/find">Find a claim</NavLink>
        <NavLink to="/import">Upload files</NavLink>
        <NavLink to="/dashboard">Money recovered</NavLink>
        <button className="link" onClick={signOut}>Sign out</button>
      </nav>
      <main>
        <Routes>
          <Route path="/" element={<TodayPage />} />
          <Route path="/find" element={<FindClaimPage />} />
          <Route path="/claims/:id" element={<ClaimPage />} />
          <Route path="/import" element={<ImportPage />} />
          <Route path="/dashboard" element={<DashboardPage />} />
        </Routes>
      </main>
    </>
  );
}