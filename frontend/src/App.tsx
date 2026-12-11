import type { ReactNode } from "react";
import { Link, NavLink, Navigate, Route, Routes } from "react-router-dom";
import type { Role } from "./api/client";
import { useAuth } from "./auth";
import { LoginPage, RegisterPage } from "./pages/AuthPages";
import { BookingsPage } from "./pages/BookingsPage";
import { ListingPage } from "./pages/ListingPage";
import { ManageListingPage, NewListingPage } from "./pages/ListerPages";
import { SearchPage } from "./pages/SearchPage";

function RequireRole({ role, children }: { role?: Role; children: ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) return <p className="muted">Loading...</p>;
  if (user === null) return <Navigate to="/login" replace />;
  if (role !== undefined && user.role !== role) {
    return (
      <p className="error" role="alert">
        This page is for {role} accounts.
      </p>
    );
  }
  return <>{children}</>;
}

function Header() {
  const { user, logout } = useAuth();
  return (
    <header className="site-header">
      <div className="container header-inner">
        <Link to="/" className="brand">
          Turaq
        </Link>
        <nav aria-label="Main">
          <NavLink to="/" end>
            Search
          </NavLink>
          {user?.role === "lister" ? <NavLink to="/lister/new">New listing</NavLink> : null}
          {user ? <NavLink to="/bookings">My bookings</NavLink> : null}
          {user ? (
            <>
              <span className="muted user-name">
                {user.display_name} ({user.role})
              </span>
              <button type="button" className="link-button" onClick={logout}>
                Log out
              </button>
            </>
          ) : (
            <>
              <NavLink to="/login">Log in</NavLink>
              <NavLink to="/register">Register</NavLink>
            </>
          )}
        </nav>
      </div>
    </header>
  );
}

export function App() {
  return (
    <>
      <a href="#main" className="skip-link">
        Skip to content
      </a>
      <Header />
      <main id="main" className="container">
        <Routes>
          <Route path="/" element={<SearchPage />} />
          <Route path="/listings/:id" element={<ListingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route
            path="/bookings"
            element={
              <RequireRole>
                <BookingsPage />
              </RequireRole>
            }
          />
          <Route
            path="/lister/new"
            element={
              <RequireRole role="lister">
                <NewListingPage />
              </RequireRole>
            }
          />
          <Route
            path="/lister/listings/:id"
            element={
              <RequireRole role="lister">
                <ManageListingPage />
              </RequireRole>
            }
          />
          <Route path="*" element={<h1>Page not found</h1>} />
        </Routes>
      </main>
      <footer className="container site-footer muted">
        Prices are in Kazakhstani tenge (KZT). Monthly total = rent + utilities.
      </footer>
    </>
  );
}
