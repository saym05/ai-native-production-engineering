import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { App } from "./App";
import { AuthProvider } from "./auth";
import { captureUtm, trackLanding } from "./funnel";
import { consumeGoogleRedirect } from "./google";
import { I18nProvider } from "./i18n/i18n";
import { loadLocations } from "./locations";
import "./styles.css";
import "./motion/motion.css";

const root = document.getElementById("root");
if (root === null) throw new Error("#root element missing");

// Before the router reads the URL, so the UTM tags are gone when it does.
consumeGoogleRedirect();
captureUtm();
trackLanding();
loadLocations();

createRoot(root).render(
  <StrictMode>
    <I18nProvider>
      <BrowserRouter>
        <AuthProvider>
          <App />
        </AuthProvider>
      </BrowserRouter>
    </I18nProvider>
  </StrictMode>,
);
