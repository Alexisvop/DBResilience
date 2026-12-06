import { Rail } from "./components/Rail";
import { TopBar } from "./components/TopBar";
import { Hero } from "./components/Hero";
import { Plain } from "./components/Plain";
import { Record } from "./components/Record";
import { Replay } from "./components/Replay";
import { Labs } from "./components/Labs";
import { Method } from "./components/Method";
import { Footer } from "./components/Footer";
import { useLang } from "./lang";

export function App() {
  const { t } = useLang();
  return (
    <>
      <a className="skip" href="#record">
        {t.skip}
      </a>
      <div className="page">
        <Rail />
        <main className="main">
          <TopBar />
          <Hero />
          <Plain />
          <Record />
          <Replay />
          <Labs />
          <Method />
          <Footer />
        </main>
      </div>
    </>
  );
}
