import { Navbar } from "../components/layout/Navbar";
import { Hero } from "../components/landing/Hero";
import { Features } from "../components/landing/Features";
import { Testimonials } from "../components/landing/Testimonials";
import { FAQ } from "../components/landing/FAQ";
import { CTA } from "../components/landing/CTA";
import { Footer } from "../components/layout/Footer";
import { SEO } from "../components/layout/SEO";

const Index = () => {
  return (
    <div className="min-h-screen bg-background">
      <SEO
        title="ManagerX - Discord Bot"
        description="ManagerX - Moderation, Levelsystem, Globalchat und mehr für deinen Discord Server. Entdecke die Power der nächsten Generation."
      />
      <Navbar />
      <Hero />
      <section className="container mx-auto px-4 py-16 md:py-24" aria-labelledby="hosting-title">
        <div className="mx-auto max-w-5xl overflow-hidden rounded-[2rem] border border-white/10 bg-white/[0.03] p-6 text-center shadow-2xl shadow-black/20 md:p-10">
          <p className="mb-3 text-xs font-bold uppercase tracking-[0.3em] text-primary">Unser Hoster</p>
          <h2 id="hosting-title" className="mb-8 text-2xl font-bold text-white md:text-3xl">
            Bot und Webseiten von ManagerX laufen auf den Servern von Novium.
          </h2>
          <a
            href="https://novium.world"
            target="_blank"
            rel="noopener noreferrer"
            aria-label="Novium Hosting-Partner besuchen"
            className="mx-auto block max-w-4xl rounded-2xl focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
          >
            <img
              src="https://images.novium.world/sponsored/sponsored-banner.png"
              alt="Novium – Hosting-Partner von ManagerX"
              loading="lazy"
              decoding="async"
              referrerPolicy="no-referrer"
              className="h-auto w-full rounded-2xl"
            />
          </a>
        </div>
      </section>
      <Features />
      <Testimonials />
      <FAQ />
      <CTA />
      <Footer />
    </div>
  );
};

export default Index;
