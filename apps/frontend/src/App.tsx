import { Navigate, Route, Routes } from "react-router-dom";

import { RequireAdmin, RequireAuth } from "./auth/guards";
import Layout from "./components/Layout";
import About from "./pages/About";
import Admin from "./pages/Admin";
import Models from "./pages/admin/Models";
import Moderation from "./pages/admin/Moderation";
import Users from "./pages/admin/Users";
import BotFarm from "./pages/sandbox/BotFarm";
import CascadeView from "./pages/sandbox/CascadeView";
import Compare from "./pages/sandbox/Compare";
import SandboxOverview from "./pages/sandbox/Overview";
import Simulator from "./pages/sandbox/Simulator";
import DataReliability from "./pages/DataReliability";
import Explorer from "./pages/Explorer";
import GraphDetail from "./pages/GraphDetail";
import Login from "./pages/Login";
import NotFound from "./pages/NotFound";
import Results from "./pages/Results";
import { AuthPage, Home, PostPage, ProfilePage } from "./social/pages";
import SocialRoot, { Shell } from "./social/SocialLayout";

// Bảng route khớp DATA_BOUNDARY.md mục 5; đổi route thì cập nhật bảng đó.
export default function App() {
  const guard = (el: JSX.Element) => <RequireAuth>{el}</RequireAuth>;
  const admin = (el: JSX.Element) => guard(<RequireAdmin>{el}</RequireAdmin>);
  return (
    <Routes>
      {/* Trại bot: trang độc lập, layout riêng, chỉ admin */}
      <Route path="botfarm" element={admin(<BotFarm />)} />
      {/* Cổng mạng xã hội mô phỏng: layout và đăng nhập thành viên riêng */}
      <Route path="social" element={<SocialRoot />}>
        <Route path="login" element={<AuthPage />} />
        <Route element={<Shell />}>
          <Route index element={<Home />} />
          <Route path="p/:id" element={<PostPage />} />
          <Route path="u/:handle" element={<ProfilePage />} />
        </Route>
      </Route>
      <Route element={<Layout />}>
        <Route path="login" element={<Login />} />
        <Route index element={guard(<Explorer />)} />
        <Route path="graphs/:ds/:gid" element={guard(<GraphDetail />)} />
        <Route path="blog/*" element={<Navigate to="/social" replace />} />
        <Route path="sandbox" element={admin(<SandboxOverview />)} />
        <Route path="sandbox/simulator" element={admin(<Simulator />)} />
        <Route path="sandbox/news/:id" element={admin(<CascadeView />)} />
        <Route path="sandbox/news/:id/compare" element={admin(<Compare />)} />
        <Route path="results" element={guard(<Results />)} />
        <Route path="data-reliability" element={guard(<DataReliability />)} />
        <Route path="about" element={guard(<About />)} />
        <Route path="admin" element={<Navigate to="/admin/system" replace />} />
        <Route path="admin/system" element={admin(<Admin />)} />
        <Route path="admin/models" element={admin(<Models />)} />
        <Route path="admin/moderation" element={admin(<Moderation />)} />
        <Route path="admin/users" element={admin(<Users />)} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  );
}
