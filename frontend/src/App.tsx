import { Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import Dashboard from "./pages/Dashboard";
import Upload from "./pages/Upload";
import Executions from "./pages/Executions";
import Review from "./pages/Review";
import Integrations from "./pages/Integrations";
import DLQ from "./pages/DLQ";

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/upload" element={<Upload />} />
        <Route path="/executions" element={<Executions />} />
        <Route path="/review" element={<Review />} />
        <Route path="/integrations" element={<Integrations />} />
        <Route path="/dlq" element={<DLQ />} />
      </Routes>
    </Layout>
  );
}
