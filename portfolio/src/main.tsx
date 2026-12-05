import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "@fontsource/ibarra-real-nova/400.css";
import "@fontsource/ibarra-real-nova/400-italic.css";
import "@fontsource/ibarra-real-nova/600.css";
import "@fontsource/ibarra-real-nova/700.css";
import "@fontsource/courier-prime/400.css";
import "@fontsource/courier-prime/700.css";
import "./styles.css";
import { LangProvider } from "./lang";
import { App } from "./App";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <LangProvider>
      <App />
    </LangProvider>
  </StrictMode>,
);
