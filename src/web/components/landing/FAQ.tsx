import { memo } from "react";
import { motion } from "framer-motion";
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";
import { HelpCircle, Sparkles, Terminal, ShieldCheck, GitBranch, Layout } from "lucide-react";

const faqs = [
  {
    question: "Warum V2.0.0 und was hat sich geändert?",
    answer: "Die V2 ist ein kompletter Rewrite der Kern-Architektur. Wir haben das System auf 90 hochperformante Slash-Commands optimiert, um Redundanzen zu vermeiden. Das Ergebnis ist ein sauberer Sync mit der Discord-API ohne doppelte Befehle oder Verzögerungen."
  },
  {
    question: "Ist ManagerX Open Source und welche Lizenz wird genutzt?",
    answer: "Ja! ManagerX ist vollständig Open Source und wird transparent auf GitHub unter 'ManagerX Development' entwickelt. Das Projekt steht unter der GPL-3.0 Lizenz, was bedeutet, dass der Code frei bleibt und die Rechte der Community dauerhaft geschützt sind."
  },
  {
    question: "Kann man ManagerX selbst hosten?",
    answer: "Absolut. Dank der ressourcensparenden V2-Architektur läuft ManagerX extrem effizient. Er kann problemlos auf kleinen Instanzen oder sogar Free-Hosting-Servern betrieben werden, ohne an Performance bei den 90 Commands einzubüßen."
  },
  {
    question: "Wie steht es um die Sicherheit?",
    answer: "Sicherheit ist in der V2 fest verankert. Durch die ausschließliche Nutzung von Slash-Commands können Berechtigungen direkt über die Discord-Integration verwaltet werden. Da der Code Open Source ist, kann zudem jeder die Sicherheitsstandards im Repository einsehen."
  },
  {
    question: "Ist ManagerX kostenlos?",
    answer: "Ja, ManagerX ist und bleibt kostenlos. Sowohl die Nutzung unseres öffentlichen Bots als auch der Zugriff auf den Quellcode für das Self-Hosting sind ohne Kosten verbunden."
  },
  {
    question: "Wie funktioniert das Levelsystem in der V2?",
    answer: "Das XP-System wurde für die V2 komplett optimiert. Es trackt Text- und Voice-Aktivität zuverlässiger und bietet eine stabile Basis für serverübergreifende Leaderboards, die aktuell im Rahmen der V2-Entwicklung ausgebaut werden."
  },
  {
    question: "Wo finde ich Hilfe oder Support?",
    answer: "Mit aktuell 16 Servern bieten wir sehr persönlichen Support. Du kannst unserem Discord-Server beitreten oder direkt im GitHub-Repository unter 'ManagerX-Development/ManagerX' Issues erstellen, falls du technische Fragen hast."
  }
];

export const FAQ = memo(function FAQ() {
  return (
    <section id="faq" className="relative py-32 overflow-hidden">
      {/* Premium Background */}
      <div className="absolute inset-0 bg-gradient-to-b from-background via-accent/5 to-primary/5" />
      <div className="absolute top-1/3 right-0 w-[600px] h-[600px] bg-primary/10 blur-[150px] rounded-full" />
      <div className="absolute bottom-0 left-1/4 w-[500px] h-[500px] bg-accent/10 blur-[150px] rounded-full" />

      <div className="container mx-auto relative z-10 px-4">
        <div className="flex flex-col items-center text-center max-w-4xl mx-auto mb-20">
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-full glass border border-white/10 mb-8"
          >
            <HelpCircle className="w-3.5 h-3.5 text-primary" />
            <span className="text-[11px] font-bold uppercase tracking-[0.2em] text-foreground/70">Support & Hilfe</span>
          </motion.div>

          <motion.h2
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="text-5xl md:text-6xl font-bold mb-8 tracking-tighter"
          >
            Häufige <span className="text-transparent bg-clip-text bg-gradient-to-r from-primary to-accent">Fragen</span>
          </motion.h2>

          <motion.p
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="text-lg md:text-xl text-muted-foreground max-w-2xl font-medium leading-relaxed"
          >
            Alles Wissenswere über die Entwicklung, das Self-Hosting und unsere neue Architektur.
          </motion.p>
        </div>

        {/* FAQ Accordion */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.6 }}
          className="max-w-3xl mx-auto"
        >
          <Accordion type="single" collapsible className="space-y-3">
            {faqs.map((faq, index) => (
              <AccordionItem
                key={index}
                value={`item-${index}`}
                className="glass rounded-2xl px-6 border border-white/5 hover:border-primary/20 [&[data-state=open]]:border-primary/40 [&[data-state=open]]:shadow-[0_0_30px_rgba(220,38,38,0.15)] overflow-hidden hover:bg-white/[0.02] transition-all duration-300"
              >
                <AccordionTrigger className="text-left text-base md:text-lg font-bold text-foreground/90 hover:no-underline py-5 [&[data-state=open]]:text-primary">
                  <span className="flex items-center gap-4">
                    {index === 1 ? (
                      <GitBranch className="w-5 h-5 text-accent/70" />
                    ) : (
                      <ShieldCheck className="w-5 h-5 text-accent/50" />
                    )}
                    {faq.question}
                  </span>
                </AccordionTrigger>
                <AccordionContent className="text-muted-foreground text-sm md:text-base leading-relaxed pb-5 pl-9 border-t border-white/5 pt-4">
                  {faq.answer}
                </AccordionContent>
              </AccordionItem>
            ))}
          </Accordion>
        </motion.div>

        {/* Technical Footer Info */}
        <motion.div
          initial={{ opacity: 0 }}
          whileInView={{ opacity: 1 }}
          className="mt-16 flex flex-wrap justify-center gap-6 text-[10px] font-mono text-muted-foreground uppercase tracking-[0.2em]"
        >
          <div className="flex items-center gap-1.5 border border-white/5 px-3 py-1 rounded-full bg-white/5">
            <Layout className="w-3 h-3" /> Core: EzCord 0.7.4
          </div>
          <div className="flex items-center gap-1.5 border border-white/5 px-3 py-1 rounded-full bg-white/5">
            <GitBranch className="w-3 h-3" /> Repo: ManagerX-Development
          </div>
          <div className="flex items-center gap-1.5 border border-accent/20 px-3 py-1 rounded-full bg-accent/5 text-accent">
            <ShieldCheck className="w-3 h-3" /> License: GPL-3.0
          </div>
        </motion.div>
      </div>
    </section>
  );
});