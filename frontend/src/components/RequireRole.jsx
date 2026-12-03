import { Navigate, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../auth.jsx";
import { Alert, Loading } from "./Feedback.jsx";

export default function RequireRole({ role }) {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading) return <Loading />;
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  if (user.role !== role) return <Alert>Accès non autorisé pour votre rôle.</Alert>;
  return <Outlet />;
}
