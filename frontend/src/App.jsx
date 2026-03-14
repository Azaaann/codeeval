import { createContext, useContext, useState, useEffect } from "react";
import { Routes, Route, Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { getMe } from "./api/client";
import Dashboard from "./pages/Dashboard";
import PRQueue from "./pages/PRQueue";
import AnnotationView from "./pages/AnnotationView";
import DatasetExport from "./pages/DatasetExport";
import Login from "./pages/Login";

const AuthContext = createContext(null);

export function useAuth() {
  return useContext(AuthContext);
}

function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const token = localStorage.getItem("token");

  useEffect(() => {
    if (!token) {
      setLoading(false);
      return;
    }
    getMe()
      .then((res) => setUser(res.data))
      .catch(() => localStorage.removeItem("token"))
      .finally(() => setLoading(false));
  }, [token]);

  function logout() {
    localStorage.removeItem("token");
    setUser(null);
  }

  function onLogin(userData) {
    setUser(userData);
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-950 flex items-center justify-center">
        <div className="text-gray-400 text-lg">Loading...</div>
      </div>
    );
  }

  return (
    <AuthContext.Provider value={{ user, token, logout, onLogin }}>
      {children}
    </AuthContext.Provider>
  );
}

function RequireAuth({ children }) {
  const { token } = useAuth();
  const location = useLocation();
  if (!token) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }
  return children;
}

function NavBar() {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  if (!user) return null;

  const links = [
    { to: "/", label: "Dashboard" },
    { to: "/queue", label: "PR Queue" },
    { to: "/dataset", label: "Dataset" },
  ];

  function handleLogout() {
    logout();
    navigate("/login");
  }

  return (
    <nav className="bg-gray-900 border-b border-gray-800">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-14">
          <div className="flex items-center gap-1">
            <Link to="/" className="text-white font-bold text-lg mr-6 tracking-tight">
              CodeEval
            </Link>
            {links.map((link) => (
              <Link
                key={link.to}
                to={link.to}
                className={`px-3 py-2 rounded-md text-sm font-medium transition-colors ${
                  location.pathname === link.to
                    ? "bg-gray-800 text-white"
                    : "text-gray-400 hover:text-white hover:bg-gray-800/50"
                }`}
              >
                {link.label}
              </Link>
            ))}
          </div>
          <div className="flex items-center gap-4">
            <span className="text-gray-400 text-sm">{user.username}</span>
            <button
              onClick={handleLogout}
              className="text-gray-400 hover:text-white text-sm transition-colors"
            >
              Logout
            </button>
          </div>
        </div>
      </div>
    </nav>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <div className="min-h-screen bg-gray-950 text-gray-100">
        <NavBar />
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route
            path="/"
            element={
              <RequireAuth>
                <Dashboard />
              </RequireAuth>
            }
          />
          <Route
            path="/queue"
            element={
              <RequireAuth>
                <PRQueue />
              </RequireAuth>
            }
          />
          <Route
            path="/annotate/:prId"
            element={
              <RequireAuth>
                <AnnotationView />
              </RequireAuth>
            }
          />
          <Route
            path="/dataset"
            element={
              <RequireAuth>
                <DatasetExport />
              </RequireAuth>
            }
          />
        </Routes>
      </div>
    </AuthProvider>
  );
}
