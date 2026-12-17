import { useLayoutEffect, useRef, useState, ViewTransition } from "react";
import type { ReactNode } from "react";
import { Link, NavLink, Navigate, Route, Routes, useLocation } from "react-router-dom";
import type { Role } from "./api/client";
import mark from "./assets/favicon.svg";
import { useAuth } from "./auth";
import { Brand } from "./components/Brand";
import { LanguageSwitcher } from "./components/LanguageSwitcher";
import { usePageTitle } from "./components/states";
import { useI18n } from "./i18n/i18n";
import { AnalyticsPage } from "./pages/AnalyticsPage";
import { AlertsPage } from "./pages/AlertsPage";
import { LoginPage, RegisterPage } from "./pages/AuthPages";
import { BookingPage } from "./pages/BookingPage";
import { BookingsPage } from "./pages/BookingsPage";
import { CreditsPage } from "./pages/CreditsPage";
import { ListingPage } from "./pages/ListingPage";
import { ManageListingPage, NewListingPage } from "./pages/ListerPages";
import { ForgotPasswordPage, ResetPasswordPage } from "./pages/PasswordPages";
import { SearchPage } from "./pages/SearchPage";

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
  const { pathname } = useLocation();
  // The menu belongs to the page it was opened on, so navigating closes it.
  const [openOn, setOpenOn] = useState<string | null>(null);
  const open = openOn === pathname;
  return (
    <header
      className="site-header"
      onKeyDown={(e) => {
        if (e.key === "Escape") setOpenOn(null);
      }}
    >
      <div className="container header-inner">
        <Brand />
        <span className="brand-tag" aria-hidden="true">
          {t("brand.tagline")}
        </span>
        <button
          type="button"
          className="menu-toggle secondary"
          aria-expanded={open}
          aria-controls="site-menu"
          onClick={() => {
            setOpenOn(open ? null : pathname);
          }}
        >
          {t("nav.menu")}
        </button>
        <div id="site-menu" className={open ? "site-menu open" : "site-menu"}>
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
                #{user.id} {user.display_name} ({t(user.role === "lister" ? "role.lister" : "role.renter")})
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
        <LanguageSwitcher />
        </div>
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
  useLayoutEffect(() => {
    if (previous.current === pathname) return;
    previous.current = pathname;
    main.current?.focus({ preventScroll: true });
    window.scrollTo(0, 0);
  }, [pathname]);
  return main;
}

export function App() {
  const { t } = useI18n();
  const { pathname } = useLocation();
  const main = useFocusOnNavigation();
  return (
    <>
      <a href="#main" className="skip-link">
        {t("app.skip")}
      </a>
      <Header />
      <main id="main" className="container" tabIndex={-1} ref={main}>
        <ViewTransition
          key={pathname}
          default="none"
          enter="page-in"
          exit="page-out"
          update={{ lang: "lang-swap", default: "none" }}
        >
        <div className="page">
        <Routes>
          <Route path="/admin/analytics" element={<RequireRole><AnalyticsPage /></RequireRole>} />
          <Route path="/" element={<SearchPage />} />
          <Route path="/listings/:id" element={<ListingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/reset-password" element={<ResetPasswordPage />} />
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
          <Route path="/credits" element={<CreditsPage />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
        </div>
        </ViewTransition>
      </main>
      <footer className="site-footer">
        <div className="container">
          <p className="brand-word">
            <img src={mark} alt="" width="28" height="28" />
            Turaq
          </p>
          <p>{t("app.footer")}</p>
          <p>
            {t("footer.art")} <Link to="/credits">{t("footer.credits")}</Link>
          </p>
        </div>
      </footer>
    </>
  );
}
