// Trasy aplikacji: który ekran pokazać pod jakim adresem.
import { Route, Routes } from "react-router-dom";
import MainLayout from "./layouts/MainLayout.jsx";
import StatusState from "./components/StatusState.jsx";
import DashboardPage from "./pages/dashboard/DashboardPage.jsx";
import NewsPage from "./pages/news/NewsPage.jsx";
import PlayerDatabasePage from "./pages/player-database/PlayerDatabasePage.jsx";
import PlayerProfilePage from "./pages/player-profile/PlayerProfilePage.jsx";
import PlayerComparisonPage from "./pages/player-comparison/PlayerComparisonPage.jsx";
import SquadBuilderPage from "./pages/squad-builder/SquadBuilderPage.jsx";
import TacticsPage from "./pages/tactics/TacticsPage.jsx";
import OptimizationPage from "./pages/optimization/OptimizationPage.jsx";
import ScenariosPage from "./pages/scenarios/ScenariosPage.jsx";

export default function App() {
  return (
    <Routes>
      <Route element={<MainLayout />}>
        <Route index element={<DashboardPage />} />
        <Route path="news" element={<NewsPage />} />
        <Route path="players" element={<PlayerDatabasePage />} />
        <Route path="players/:playerId" element={<PlayerProfilePage />} />
        <Route path="comparison" element={<PlayerComparisonPage />} />
        <Route path="squad" element={<SquadBuilderPage />} />
        <Route path="tactics" element={<TacticsPage />} />
        <Route path="optimization" element={<OptimizationPage />} />
        <Route path="scenarios" element={<ScenariosPage />} />
        <Route path="*" element={<StatusState kind="error" title="Nie ma takiej strony" />} />
      </Route>
    </Routes>
  );
}
