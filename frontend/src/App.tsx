import { useEffect, useRef } from "react";
import type { ReactNode } from "react";
import { Link, NavLink, Navigate, Route, Routes, useLocation } from "react-router-dom";
import type { Role } from "./api/client";
import { useAuth } from "./auth";
import { LanguageSwitcher } from "./components/LanguageSwitcher";
import { usePageTitle } from "./components/states";
import { useI18n } from "./i18n/i18n";
import { AlertsPage } from "./pages/AlertsPage";
import { LoginPage, RegisterPage } from "./pages/AuthPages";
import { BookingPage } from "./pages/BookingPage";
import { BookingsPage } from "./pages/BookingsPage";
import { ListingPage } from "./pages/ListingPage";
import { ManageListingPage, NewListingPage } from "./pages/ListerPages";
import { SearchPage } from "./pages/SearchPage";

const env = import.meta.env as Record<string, string | undefined>;

function RequireRole({ role, children }: { role?: Role; children: ReactNode }) {
  const { user, loading } = useAuth();
  const { t } = useI18n();
  if (loading) return <p className="muted">{t("common.loading")}</p>;
  if (user === null) return <Navigate to="/login" replace />;
  if (role !== undefined && user.role !== role) {
    return (
      <p className="notice notice-error" role="alert">
        {t(role === "lister" ? "role.required.lister" : "role.required.renter")}
      </p>
    );
  }
  return <>{children}</>;
}

function Header() {
  const { user, logout } = useAuth();
  const { t } = useI18n();
  return (
    <header className="site-header">
      <div className="container header-inner">
        <Link to="/" className="brand">
          Turaq
        </Link>
        <LanguageSwitcher />
        <nav aria-label={t("nav.main")}>
          <NavLink to="/" end>
            {t("nav.search")}
          </NavLink>
          {user?.role === "lister" ? (
            <NavLink to="/lister/new">{t("nav.newListing")}</NavLink>
          ) : null}
          {user ? <NavLink to="/bookings">{t("nav.bookings")}</NavLink> : null}
          {user ? <NavLink to="/alerts">{t("nav.alerts")}</NavLink> : null}
          {user ? (
            <span className="account">
              <span className="user-name">
                {user.display_name} ({t(user.role === "lister" ? "role.lister" : "role.renter")})
              </span>
              <button type="button" className="link-button" onClick={logout}>
                {t("nav.logout")}
              </button>
            </span>
          ) : (
            <span className="account">
              <NavLink to="/login">{t("nav.login")}</NavLink>
              <NavLink to="/register">{t("nav.register")}</NavLink>
            </span>
          )}
        </nav>
      </div>
    </header>
  );
}

function NotFound() {
  const { t } = useI18n();
  usePageTitle(t("common.notFound"));
  return (
    <>
      <h1>{t("common.notFound")}</h1>
      <p>
        <Link to="/">{t("common.back")}</Link>
      </p>
    </>
  );
}

/** After a client-side navigation, move focus to the new content (not on first load). */
function useFocusOnNavigation() {
  const { pathname } = useLocation();
  const main = useRef<HTMLElement>(null);
  const previous = useRef(pathname);
  useEffect(() => {
    if (previous.current === pathname) return;
    previous.current = pathname;
    main.current?.focus({ preventScroll: true });
    window.scrollTo(0, 0);
  }, [pathname]);
  return main;
}

export function App() {
  const { t } = useI18n();
  const main = useFocusOnNavigation();
  return (
    <>
      <a href="#main" className="skip-link">
        {t("app.skip")}
      </a>
      {env.VITE_DEMO_DATA === "1" ? (
        <aside className="demo-banner" aria-label="Demo">
          {t("app.demo")}
        </aside>
      ) : null}
      <Header />
      <main id="main" className="container" tabIndex={-1} ref={main}>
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
            path="/bookings/:id"
            element={
              <RequireRole>
                <BookingPage />
              </RequireRole>
            }
          />
          <Route
            path="/alerts"
            element={
              <RequireRole>
                <AlertsPage />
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
          <Route path="*" element={<NotFound />} />
        </Routes>
      </main>
      <footer className="container site-footer">{t("app.footer")}</footer>
    </>
  );
}
