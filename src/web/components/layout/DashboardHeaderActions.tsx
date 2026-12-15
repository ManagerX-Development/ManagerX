import { Link, useNavigate } from "react-router-dom";
import { ArrowLeft, LogOut, Server } from "lucide-react";
import { useAuth } from "../core/AuthProvider";

interface DashboardHeaderActionsProps {
  backTo?: string;
  backLabel?: string;
  showServers?: boolean;
}

export default function DashboardHeaderActions({
  backTo,
  backLabel = "Zurück",
  showServers = true,
}: DashboardHeaderActionsProps) {
  const { logout } = useAuth();
  const navigate = useNavigate();
  const actionClass = "inline-flex h-9 items-center gap-2 rounded-lg border border-white/[0.08] bg-white/[0.035] px-3 text-xs font-medium text-white/65 transition-colors hover:border-white/[0.14] hover:bg-white/[0.07] hover:text-white";

  return (
    <div className="flex shrink-0 items-center gap-2">
      {backTo && (
        <Link to={backTo} className={actionClass}>
          <ArrowLeft className="h-4 w-4" />
          <span className="hidden sm:inline">{backLabel}</span>
        </Link>
      )}
      {showServers && (
        <Link to="/dash/guilds" className={actionClass} title="Serverauswahl">
          <Server className="h-4 w-4" />
          <span className="hidden sm:inline">Server</span>
        </Link>
      )}
      <button
        type="button"
        onClick={() => {
          logout();
          navigate("/dash/login", { replace: true });
        }}
        className="inline-flex h-9 items-center gap-2 rounded-lg border border-white/[0.08] bg-white/[0.035] px-2 sm:px-3 text-xs font-medium text-white/55 transition-colors hover:border-red-400/20 hover:bg-red-400/[0.08] hover:text-red-200"
        title="Abmelden"
      >
        <LogOut className="h-4 w-4" />
        <span className="hidden sm:inline">Abmelden</span>
      </button>
    </div>
  );
}
