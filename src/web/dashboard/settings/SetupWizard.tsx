import { useEffect, useState } from "react";
import { Link, Navigate } from "react-router-dom";
import { motion } from "framer-motion";
import {
  ArrowLeft,
  ArrowRight,
  Bot,
  Check,
  ClipboardList,
  Hash,
  MessageSquare,
  Shield,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { useAuth } from "../../components/core/AuthProvider";
import { SearchableSelect } from "../../components/ui/SearchableSelect";
import { API_URL } from "../../lib/api";
import DashboardHeaderActions from "../../components/layout/DashboardHeaderActions";

interface Channel {
  id: string;
  name: string;
}

interface Role {
  id: string;
  name: string;
  color?: string;
}

interface ApiResponse {
  success?: boolean;
  detail?: string;
  channels?: Channel[];
  roles?: Role[];
  data?: Record<string, unknown>;
}

const steps = [
  { title: "Willkommen", icon: MessageSquare },
  { title: "Auto-Rolle", icon: ShieldCheck },
  { title: "Anti-Spam", icon: Shield },
  { title: "Server-Logs", icon: ClipboardList },
];

const asString = (value: unknown) =>
  typeof value === "string" || typeof value === "number" ? String(value) : "";

const apiRequest = async (
  token: string,
  path: string,
  body?: Record<string, string | number | boolean | null>,
) => {
  const response = await fetch(`${API_URL}${path}`, {
    method: body ? "POST" : "GET",
    headers: {
      Authorization: `Bearer ${token}`,
      ...(body ? { "Content-Type": "application/json" } : {}),
    },
    ...(body ? { body: JSON.stringify(body) } : {}),
  });

  let payload: ApiResponse;
  try {
    payload = await response.json();
  } catch {
    throw new Error("Der Server hat eine ungültige Antwort zurückgegeben.");
  }

  if (!response.ok || payload.success === false) {
    throw new Error(payload.detail || `Anfrage fehlgeschlagen (${response.status}).`);
  }

  return payload;
};

export default function SetupWizard() {
  const { token, selectedGuildId, guilds } = useAuth();
  const [step, setStep] = useState(0);
  const [channels, setChannels] = useState<Channel[]>([]);
  const [roles, setRoles] = useState<Role[]>([]);
  const [welcomeEnabled, setWelcomeEnabled] = useState(false);
  const [initialWelcomeEnabled, setInitialWelcomeEnabled] = useState(false);
  const [welcomeChannelId, setWelcomeChannelId] = useState("");
  const [initialWelcomeChannelId, setInitialWelcomeChannelId] = useState("");
  const [welcomeMessage, setWelcomeMessage] = useState("Willkommen %mention% auf %servername%!");
  const [autoRoleId, setAutoRoleId] = useState("");
  const [initialAutoRoleId, setInitialAutoRoleId] = useState("");
  const [antiSpamEnabled, setAntiSpamEnabled] = useState(false);
  const [antiSpamConfigured, setAntiSpamConfigured] = useState(false);
  const [maxMessages, setMaxMessages] = useState(5);
  const [timeFrame, setTimeFrame] = useState(10);
  const [spamLogChannelId, setSpamLogChannelId] = useState("");
  const [logChannelId, setLogChannelId] = useState("");
  const [initialLogChannelId, setInitialLogChannelId] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [loadError, setLoadError] = useState("");
  const [loadAttempt, setLoadAttempt] = useState(0);

  const guildId = selectedGuildId;
  const guildName = guilds.find((guild) => String(guild.id) === guildId)?.name ?? "dein Server";

  useEffect(() => {
    if (!token || !guildId) return;
    let isCurrent = true;

    const loadSettings = async () => {
      setLoading(true);
      setLoadError("");
      try {
        const [channelData, roleData, welcomeData, autoRoleData, spamData, loggingData] =
          await Promise.all([
            apiRequest(token, `/dashboard/guilds/${guildId}/channels`),
            apiRequest(token, `/dashboard/guilds/${guildId}/roles`),
            apiRequest(token, `/dashboard/settings/${guildId}/welcome`),
            apiRequest(token, `/dashboard/settings/${guildId}/autorole`),
            apiRequest(token, `/dashboard/settings/${guildId}/antispam`),
            apiRequest(token, `/dashboard/settings/${guildId}/logging`),
          ]);

        if (!isCurrent) return;

        const welcome = welcomeData.data ?? {};
        const autoRole = autoRoleData.data ?? {};
        const spam = spamData.data ?? {};
        const logging = loggingData.data ?? {};
        const savedRoleId = asString(autoRole.role_id);

        setChannels(channelData.channels ?? []);
        setRoles(roleData.roles ?? []);
        const savedWelcomeChannelId = asString(welcome.channel_id);
        const savedWelcomeEnabled = Boolean(savedWelcomeChannelId) && welcome.enabled !== false;
        setWelcomeEnabled(savedWelcomeEnabled);
        setInitialWelcomeEnabled(savedWelcomeEnabled);
        setWelcomeChannelId(savedWelcomeChannelId);
        setInitialWelcomeChannelId(savedWelcomeChannelId);
        if (typeof welcome.welcome_message === "string" && welcome.welcome_message) {
          setWelcomeMessage(welcome.welcome_message);
        }
        setAutoRoleId(savedRoleId);
        setInitialAutoRoleId(savedRoleId);
        const hasSpamSettings = Object.keys(spam).length > 0;
        setAntiSpamConfigured(hasSpamSettings);
        setAntiSpamEnabled(hasSpamSettings);
        if (typeof spam.max_messages === "number") setMaxMessages(spam.max_messages);
        if (typeof spam.time_frame === "number") setTimeFrame(spam.time_frame);
        setSpamLogChannelId(asString(spam.log_channel_id));
        const savedLogChannelId = asString(logging.channel_id);
        setLogChannelId(savedLogChannelId);
        setInitialLogChannelId(savedLogChannelId);
      } catch (requestError) {
        if (isCurrent) {
          setLoadError(requestError instanceof Error ? requestError.message : "Einstellungen konnten nicht geladen werden.");
        }
      } finally {
        if (isCurrent) setLoading(false);
      }
    };

    loadSettings();
    return () => {
      isCurrent = false;
    };
  }, [token, guildId, loadAttempt]);

  if (!token) return <Navigate to="/dash/login" replace />;
  if (!guildId) return <Navigate to="/dash/guilds" replace />;

  const saveAndContinue = async () => {
    setSaving(true);
    setError("");
    try {
      if (step === 0) {
        if (welcomeEnabled && !welcomeChannelId) {
          throw new Error("Wähle zuerst einen Willkommens-Kanal aus.");
        }
        await apiRequest(token, `/dashboard/settings/${guildId}/welcome`, {
          channel_id: welcomeChannelId || null,
          enabled: welcomeEnabled,
          welcome_message: welcomeMessage.trim() || null,
        });
        setInitialWelcomeEnabled(welcomeEnabled);
        setInitialWelcomeChannelId(welcomeChannelId);
      } else if (step === 1 && autoRoleId && autoRoleId !== initialAutoRoleId) {
        await apiRequest(token, `/dashboard/settings/${guildId}/autorole`, { role_id: autoRoleId });
        setInitialAutoRoleId(autoRoleId);
      } else if (step === 2 && antiSpamEnabled) {
        if (!Number.isInteger(maxMessages) || maxMessages < 1 || maxMessages > 50) {
          throw new Error("Die Nachrichtenanzahl muss zwischen 1 und 50 liegen.");
        }
        if (!Number.isInteger(timeFrame) || timeFrame < 1 || timeFrame > 60) {
          throw new Error("Der Zeitraum muss zwischen 1 und 60 Sekunden liegen.");
        }
        await apiRequest(token, `/dashboard/settings/${guildId}/antispam`, {
          max_messages: maxMessages,
          time_frame: timeFrame,
          log_channel_id: spamLogChannelId || null,
        });
        setAntiSpamConfigured(true);
      } else if (step === 3 && logChannelId) {
        await apiRequest(token, `/dashboard/settings/${guildId}/logging`, { channel_id: logChannelId });
        setInitialLogChannelId(logChannelId);
      }

      setStep((currentStep) => currentStep + 1);
    } catch (saveError) {
      setError(saveError instanceof Error ? saveError.message : "Einstellungen konnten nicht gespeichert werden.");
    } finally {
      setSaving(false);
    }
  };

  const skipStep = () => {
    setError("");
    setStep((currentStep) => currentStep + 1);
  };

  const progress = step >= steps.length ? 100 : ((step + 1) / steps.length) * 100;

  return (
    <div className="min-h-screen bg-[#090b10] text-white relative overflow-hidden">
      <div className="fixed inset-0 pointer-events-none">
        <div className="absolute -top-56 right-[-8rem] h-[34rem] w-[34rem] rounded-full bg-primary/[0.05] blur-[115px]" />
        <div className="absolute bottom-[-20rem] left-[-10rem] h-[34rem] w-[34rem] rounded-full bg-indigo-500/[0.025] blur-[120px]" />
      </div>

      <main className="relative z-10 mx-auto flex min-h-screen w-full max-w-4xl flex-col px-5 py-8 md:px-8 md:py-12">
        <header className="mb-10 flex items-center justify-between">
          <Link to="/dash/settings" className="inline-flex items-center gap-2 text-sm font-semibold text-white/50 hover:text-white">
            <ArrowLeft className="h-4 w-4" />
            Zur Serverzentrale
          </Link>
          <div className="flex items-center gap-2 text-xs font-black uppercase tracking-[0.2em] text-primary/80">
            <Bot className="h-4 w-4" />
            ManagerX Setup
          </div>
          <DashboardHeaderActions showServers={false} />
        </header>

        <section className="mb-8">
          <div className="mb-3 inline-flex items-center gap-2 rounded-full border border-primary/20 bg-primary/10 px-3 py-1 text-[10px] font-black uppercase tracking-[0.2em] text-primary">
            <Sparkles className="h-3.5 w-3.5" />
            Einrichtung für {guildName}
          </div>
          <h1 className="text-3xl font-semibold tracking-tight md:text-4xl">Dein Server, startklar.</h1>
          <p className="mt-3 max-w-2xl text-sm leading-relaxed text-white/50 md:text-base">
            Richte die wichtigsten Funktionen Schritt für Schritt ein. Du kannst optionale Schritte überspringen und später jederzeit ändern.
          </p>
        </section>

        <div className="mb-8">
          <div className="mb-3 flex items-center justify-between text-xs font-bold text-white/40">
            <span>{step < steps.length ? `Schritt ${step + 1} von ${steps.length}` : "Einrichtung abgeschlossen"}</span>
            <span>{Math.round(progress)}%</span>
          </div>
          <div className="h-2 overflow-hidden rounded-full bg-white/10">
            <motion.div
              className="h-full rounded-full bg-gradient-to-r from-primary to-red-400"
              animate={{ width: `${progress}%` }}
              transition={{ duration: 0.3 }}
            />
          </div>
          <div className="mt-4 grid grid-cols-4 gap-2">
            {steps.map((item, index) => {
              const StepIcon = item.icon;
              return (
                <div key={item.title} className={`flex items-center gap-2 text-[10px] font-bold sm:text-xs ${index <= step ? "text-white/80" : "text-white/25"}`}>
                  <StepIcon className="h-3.5 w-3.5 shrink-0" />
                  <span className="hidden truncate sm:inline">{item.title}</span>
                </div>
              );
            })}
          </div>
        </div>

        <motion.section
          key={step}
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          className="flex-1 rounded-3xl border border-white/[0.08] bg-white/[0.03] p-5 shadow-2xl backdrop-blur-xl md:p-8"
        >
          {loading ? (
            <div className="flex min-h-64 items-center justify-center text-sm text-white/50">Server-Einstellungen werden geladen …</div>
          ) : loadError ? (
            <div className="flex min-h-64 flex-col items-center justify-center gap-4 text-center">
              <p className="max-w-lg text-sm text-red-300">{loadError}</p>
              <button onClick={() => setLoadAttempt((attempt) => attempt + 1)} className="rounded-xl border border-white/10 px-4 py-2 text-sm font-bold hover:bg-white/5">
                Erneut laden
              </button>
            </div>
          ) : step === 0 ? (
            <>
              <h2 className="mb-2 flex items-center gap-3 text-2xl font-black">
                <MessageSquare className="h-6 w-6 text-primary" />
                Neue Mitglieder begrüßen
              </h2>
              <p className="mb-7 text-sm text-white/45">Wähle einen Kanal und passe die Willkommensnachricht an.</p>
              <label className="mb-2 block text-sm font-bold text-white/80">Willkommens-Kanal</label>
              <SearchableSelect
                options={channels}
                value={welcomeChannelId}
                onChange={setWelcomeChannelId}
                placeholder="Kanal auswählen …"
                type="channel"
              />
              <label className="mb-2 mt-6 block text-sm font-bold text-white/80" htmlFor="setup-welcome-message">Nachricht</label>
              <textarea
                id="setup-welcome-message"
                value={welcomeMessage}
                onChange={(event) => setWelcomeMessage(event.target.value)}
                maxLength={2000}
                rows={4}
                className="w-full resize-y rounded-xl border border-white/10 bg-black/20 p-4 text-sm text-white outline-none focus:border-primary/50"
              />
              <p className="mt-2 text-xs text-white/35">Platzhalter: %mention%, %user%, %servername%, %membercount%</p>
              <label className="mt-5 flex items-center gap-3 text-sm text-white/70">
                <input type="checkbox" checked={welcomeEnabled} onChange={(event) => setWelcomeEnabled(event.target.checked)} className="accent-red-600" />
                Willkommensnachricht aktivieren
              </label>
            </>
          ) : step === 1 ? (
            <>
              <h2 className="mb-2 flex items-center gap-3 text-2xl font-black">
                <ShieldCheck className="h-6 w-6 text-primary" />
                Rolle automatisch vergeben
              </h2>
              <p className="mb-7 text-sm text-white/45">Optional: Weise neuen Mitgliedern beim Beitritt direkt eine Rolle zu.</p>
              <label className="mb-2 block text-sm font-bold text-white/80">Mitglieder-Rolle</label>
              <SearchableSelect
                options={roles}
                value={autoRoleId}
                onChange={setAutoRoleId}
                placeholder="Rolle auswählen oder Schritt überspringen …"
                type="role"
              />
              <p className="mt-4 rounded-xl border border-amber-400/15 bg-amber-400/5 p-4 text-xs leading-relaxed text-amber-100/70">
                Achte darauf, dass die ManagerX-Bot-Rolle in den Discord-Servereinstellungen über der ausgewählten Rolle steht.
              </p>
              {initialAutoRoleId && !autoRoleId && (
                <p className="mt-3 text-xs text-white/40">Wenn du diesen Schritt überspringst, bleibt die bisherige Auto-Rolle unverändert.</p>
              )}
            </>
          ) : step === 2 ? (
            <>
              <h2 className="mb-2 flex items-center gap-3 text-2xl font-black">
                <Shield className="h-6 w-6 text-primary" />
                Spam-Schutz einrichten
              </h2>
              <p className="mb-7 text-sm text-white/45">Lege fest, wie viele Nachrichten innerhalb eines Zeitraums erlaubt sind.</p>
              <label className="mb-2 block text-sm font-bold text-white/80" htmlFor="setup-max-messages">Maximale Nachrichten</label>
              <input
                id="setup-max-messages"
                type="number"
                min={1}
                max={50}
                value={maxMessages}
                onChange={(event) => setMaxMessages(Number(event.target.value))}
                className="mb-5 h-12 w-full rounded-xl border border-white/10 bg-black/20 px-4 text-white outline-none focus:border-primary/50"
              />
              <label className="mb-2 block text-sm font-bold text-white/80" htmlFor="setup-time-frame">Zeitraum in Sekunden</label>
              <input
                id="setup-time-frame"
                type="number"
                min={1}
                max={60}
                value={timeFrame}
                onChange={(event) => setTimeFrame(Number(event.target.value))}
                className="mb-5 h-12 w-full rounded-xl border border-white/10 bg-black/20 px-4 text-white outline-none focus:border-primary/50"
              />
              <label className="mb-2 block text-sm font-bold text-white/80">Optionaler Vorfall-Log-Kanal</label>
              <SearchableSelect
                options={channels}
                value={spamLogChannelId}
                onChange={setSpamLogChannelId}
                placeholder="Kein zusätzlicher Kanal"
                type="channel"
              />
              <label className="mt-5 flex items-center gap-3 text-sm text-white/70">
                <input type="checkbox" checked={antiSpamEnabled} onChange={(event) => setAntiSpamEnabled(event.target.checked)} className="accent-red-600" />
                Spam-Schutz mit diesen Werten einrichten
              </label>
              {antiSpamConfigured && (
                <p className="mt-3 text-xs text-white/40">Beim Überspringen bleibt eine bereits vorhandene Anti-Spam-Konfiguration unverändert.</p>
              )}
            </>
          ) : step === 3 ? (
            <>
              <h2 className="mb-2 flex items-center gap-3 text-2xl font-black">
                <ClipboardList className="h-6 w-6 text-primary" />
                Server-Ereignisse protokollieren
              </h2>
              <p className="mb-7 text-sm text-white/45">Lege einen Kanal für Moderations- und Server-Logs fest.</p>
              <label className="mb-2 block text-sm font-bold text-white/80">Log-Kanal</label>
              <SearchableSelect
                options={channels}
                value={logChannelId}
                onChange={setLogChannelId}
                placeholder="Kanal auswählen oder Schritt überspringen …"
                type="channel"
              />
              <p className="mt-4 text-xs text-white/40">Ohne Auswahl wird nichts geändert. Eine bestehende Log-Konfiguration bleibt erhalten.</p>
              <div className="mt-6 flex items-start gap-3 rounded-xl border border-white/10 bg-white/[0.02] p-4 text-xs leading-relaxed text-white/45">
                <Hash className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
                Erstelle bei Bedarf in Discord einen privaten Kanal, auf den nur Moderatoren und der Bot Zugriff haben.
              </div>
            </>
          ) : (
            <>
              <div className="mb-5 flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-500/10 text-emerald-400">
                <Check className="h-7 w-7" />
              </div>
              <h2 className="mb-2 text-2xl font-black">Grundsetup abgeschlossen</h2>
              <p className="mb-7 text-sm text-white/45">
                Deine Änderungen sind gespeichert. Übersprungene Schritte blieben unverändert; weitere Module kannst du jederzeit in der Serverzentrale konfigurieren.
              </p>
              <div className="space-y-3 rounded-2xl border border-white/[0.07] bg-black/20 p-5 text-sm">
                <p className="text-white/70"><span className="mr-2 text-emerald-400">✓</span>Willkommensnachricht {initialWelcomeEnabled ? "aktiv" : initialWelcomeChannelId ? "deaktiviert" : "nicht eingerichtet"}</p>
                <p className="text-white/70"><span className="mr-2 text-emerald-400">✓</span>Auto-Rolle {initialAutoRoleId ? "eingerichtet" : "nicht eingerichtet"}</p>
                <p className="text-white/70"><span className="mr-2 text-emerald-400">✓</span>Anti-Spam {antiSpamConfigured ? "konfiguriert" : "nicht eingerichtet"}</p>
                <p className="text-white/70"><span className="mr-2 text-emerald-400">✓</span>Server-Logs {initialLogChannelId ? "eingerichtet" : "nicht eingerichtet"}</p>
              </div>
              <Link to="/dash/settings" className="mt-7 inline-flex h-12 items-center gap-2 rounded-xl bg-primary px-6 font-bold text-white hover:bg-primary/90">
                Zur Serverzentrale
                <ArrowRight className="h-4 w-4" />
              </Link>
            </>
          )}

          {error && <p role="alert" className="mt-5 rounded-xl border border-red-500/20 bg-red-500/10 p-3 text-sm text-red-200">{error}</p>}

          {!loading && step < steps.length && (
            <div className="mt-8 flex flex-wrap items-center justify-between gap-3 border-t border-white/[0.07] pt-6">
              <button
                onClick={() => setStep((currentStep) => Math.max(0, currentStep - 1))}
                disabled={step === 0 || saving}
                className="inline-flex h-11 items-center gap-2 rounded-xl border border-white/10 px-4 text-sm font-bold text-white/60 hover:bg-white/5 disabled:invisible"
              >
                <ArrowLeft className="h-4 w-4" />
                Zurück
              </button>
              <div className="ml-auto flex items-center gap-3">
                <button onClick={skipStep} disabled={saving} className="h-11 px-4 text-sm font-bold text-white/45 hover:text-white disabled:opacity-50">
                  Überspringen
                </button>
                <button
                  onClick={saveAndContinue}
                  disabled={saving}
                  className="inline-flex h-11 items-center gap-2 rounded-xl bg-primary px-5 text-sm font-bold text-white hover:bg-primary/90 disabled:opacity-50"
                >
                  {saving ? "Speichert …" : step === steps.length - 1 ? "Speichern & fertig" : "Speichern & weiter"}
                  {!saving && <ArrowRight className="h-4 w-4" />}
                </button>
              </div>
            </div>
          )}
        </motion.section>
      </main>
    </div>
  );
}
