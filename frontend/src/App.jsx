import { Link, Navigate, Route, Routes } from "react-router-dom";
import { Empty } from "./components/Feedback.jsx";
import Layout from "./components/Layout.jsx";
import RequireRole from "./components/RequireRole.jsx";
import Home from "./pages/Home.jsx";
import OfferDetail from "./pages/OfferDetail.jsx";
import Login from "./pages/Login.jsx";
import Register from "./pages/Register.jsx";
import CandidateDashboard from "./pages/candidate/Dashboard.jsx";
import Apply from "./pages/candidate/Apply.jsx";
import AdminOffers from "./pages/admin/Offers.jsx";
import OfferForm from "./pages/admin/OfferForm.jsx";
import AdminApplications from "./pages/admin/Applications.jsx";
import Report from "./pages/admin/Report.jsx";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        {/* Site public */}
        <Route path="/" element={<Home />} />
        <Route path="/offers/:id" element={<OfferDetail />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />

        {/* Espace candidat */}
        <Route element={<RequireRole role="candidate" />}>
          <Route path="/candidate" element={<CandidateDashboard />} />
          <Route path="/candidate/apply/:offerId" element={<Apply />} />
        </Route>

        {/* Espace administrateur */}
        <Route element={<RequireRole role="admin" />}>
          <Route path="/admin" element={<Navigate to="/admin/applications" replace />} />
          <Route path="/admin/offers" element={<AdminOffers />} />
          <Route path="/admin/offers/new" element={<OfferForm />} />
          <Route path="/admin/offers/:id/edit" element={<OfferForm />} />
          <Route path="/admin/applications" element={<AdminApplications />} />
          <Route path="/admin/applications/:id" element={<Report />} />
        </Route>

        <Route path="*" element={<Empty icon="search" title="Page introuvable.">Cette adresse n’existe pas. <Link to="/">Retour à l’accueil</Link></Empty>} />
      </Route>
    </Routes>
  );
}
