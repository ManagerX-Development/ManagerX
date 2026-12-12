import { useState, useEffect, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Link, useLocation } from "react-router-dom";
import {
  Shield, Menu, X, Sparkles, Puzzle, Activity, Terminal,
  Newspaper, Users, Milestone, ChevronDown, LayoutDashboard, User, Trophy, IdCard
} from "lucide-react";
import { cn } from "../../lib/utils";
import { useAuth } from "../core/AuthProvider";

const mainLinks = [
  { label: "Commands", href: "/commands", icon: Terminal },
  { label: "Blog", href: "/blog", icon: Newspaper },
  { label: "Leaderboard", href: "/leaderboard", icon: Trophy },
];

const dropdownLinks = [
  { label: "Features", href: "/#features", icon: Sparkles },
  { label: "Plugins", href: "/plugins", icon: Puzzle },
  { label: "Profile & Badges", href: "/profiles", icon: IdCard },
  { label: "Status", href: "/status", icon: Activity },
  { label: "Roadmap", href: "/roadmap", icon: Milestone },
  { label: "Team", href: "/team", icon: Users },
];

function NavDropdown({ label, links, location }: { label: string, links: any[], location: any }) {
  const [isOpen, setIsOpen] = useState(false);
  const timeoutRef = useRef<NodeJS.Timeout | null>(null);

  const handleMouseEnter = () => {
    if (timeoutRef.current) clearTimeout(timeoutRef.current);
    setIsOpen(true);
  };

  const handleMouseLeave = () => {
    timeoutRef.current = setTimeout(() => {
      setIsOpen(false);
    }, 150);
  };

  const isActive = links.some(link => location.pathname === link.href);

  return (
    <div
      className="relative"
      onMouseEnter={handleMouseEnter}
      onMouseLeave={handleMouseLeave}
    >
      <button
        className={cn(
          "relative text-sm font-medium transition-all duration-300 group flex items-center gap-1.5 px-4 py-2 rounded-xl",
          isActive
            ? "text-primary"
            : "text-muted-foreground hover:text-foreground"
        )}
      >
        <span>{label}</span>
        <ChevronDown className={cn("w-3.5 h-3.5 transition-transform duration-300 opacity-60", isOpen && "rotate-180")} />
      </button>

      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ opacity: 0, scale: 0.95, y: 10 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.95, y: 10 }}
            transition={{ type: "spring", duration: 0.3, bounce: 0 }}
            className="absolute top-full left-0 mt-3 w-52 glass-strong rounded-[1.25rem] border border-white/10 shadow-[0_20px_50px_rgba(0,0,0,0.3)] p-2 z-50"
          >
            <div className="flex flex-col gap-0.5">
              {links.map((link) => (
                <Link
                  key={link.label}
                  to={link.href}
                  className={cn(
                    "flex items-center gap-3 px-3 py-2.5 rounded-lg transition-all text-sm font-medium",
                    location.pathname === link.href
                      ? "text-primary bg-primary/10"
                      : "text-muted-foreground hover:text-foreground hover:bg-white/5"
                  )}
                >
                  <link.icon className="w-4 h-4 opacity-70" />
                  {link.label}
                </Link>
              ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

export function Navbar() {
  const [isScrolled, setIsScrolled] = useState(false);
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);
  const location = useLocation();
  const { isAuthenticated, user } = useAuth();

  useEffect(() => {
    const handleScroll = () => {
      setIsScrolled(window.scrollY > 20);
    };
    window.addEventListener("scroll", handleScroll, { passive: true });
    return () => window.removeEventListener("scroll", handleScroll);
  }, []);

  return (
    <motion.header
      initial={{ y: -100, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      className={cn(
        "fixed top-0 left-0 right-0 z-50 transition-all duration-500",
        isScrolled ? "py-4" : "py-8"
      )}
    >
      <div className="container mx-auto px-4 flex justify-center">
        <nav className={cn(
          "flex items-center justify-between gap-8 md:gap-12 px-8 py-4 rounded-[2.5rem] transition-all duration-500 border border-transparent w-full max-w-7xl",
          isScrolled ? "glass-strong shadow-[0_20px_50px_rgba(0,0,0,0.5)] border-white/10" : "bg-transparent"
        )}>
          {/* Left: Logo */}
          <div className="flex-1 flex justify-start">
            <Link to="/" className="flex items-center gap-4 group shrink-0">
              <motion.div
                className="w-11 h-11 rounded-2xl bg-gradient-to-br from-primary to-accent flex items-center justify-center shadow-2xl shadow-primary/30 text-white relative overflow-hidden border border-white/10"
                whileHover={{ scale: 1.1, rotate: -5 }}
              >
                <div className="absolute inset-0 bg-white/10 opacity-0 group-hover:opacity-100 transition-opacity" />
                <Shield className="w-5.5 h-5.5 drop-shadow-glow" />
              </motion.div>
              <div className="flex flex-col">
                <span className="text-xl font-black tracking-tighter text-white leading-none uppercase italic">
                  Manager<span className="text-primary">X</span>
                </span>
                <span className="text-[9px] text-primary/60 font-black uppercase tracking-[0.3em] mt-1.5 opacity-80">Elite v2.0.0</span>
              </div>
            </Link>
          </div>

          {/* Center: Desktop Navigation */}
          <div className="hidden md:flex flex-[2] justify-center">
            <div className="flex items-center gap-0.5">
              {mainLinks.map((link) => (
                <Link
                  key={link.label}
                  to={link.href}
                  className={cn(
                    "relative text-[13px] font-bold transition-all duration-300 flex items-center gap-2 px-3.5 py-1.5 rounded-lg",
                    location.pathname === link.href
                      ? "text-primary bg-primary/5"
                      : "text-muted-foreground hover:text-foreground hover:bg-white/5"
                  )}
                >
                  <link.icon className={cn("w-3.5 h-3.5 opacity-60", location.pathname === link.href && "opacity-100 text-primary")} />
                  {link.label}
                </Link>
              ))}
              <NavDropdown label="Mehr" links={dropdownLinks} location={location} />
            </div>
          </div>

          {/* Right: CTA & Mobile Menu */}
          <div className="flex-1 flex justify-end items-center gap-3">
            <div className="hidden md:flex items-center gap-2">
              {isAuthenticated ? (
                <div className="flex items-center gap-2">
                  <Link
                    to="/dash/profile"
                    className="p-2 rounded-lg bg-white/5 border border-white/10 hover:border-primary/50 transition-all text-muted-foreground hover:text-white group"
                    title="Web-Profil & Badges"
                  >
                    <IdCard className="w-4 h-4" />
                  </Link>
                  <Link
                    to="/dash/user/settings"
                    className="p-2 rounded-lg bg-white/5 border border-white/10 hover:border-primary/50 transition-all text-muted-foreground hover:text-white group"
                    title="Profil-Einstellungen"
                  >
                    <User className="w-4 h-4" />
                  </Link>
                  {user?.isAdmin && (
                    <Link
                      to="/dash/admin"
                      className="p-2 rounded-lg bg-primary/10 border border-primary/20 text-primary hover:bg-primary/20 transition-all group"
                      title="Admin Zentrale"
                    >
                      <Shield className="w-4 h-4" />
                    </Link>
                  )}
                  <Link
                    to="/dash/guilds"
                    className="btn-primary inline-flex items-center gap-2 !px-4 !py-2 !text-[13px] group"
                  >
                    <LayoutDashboard className="w-3.5 h-3.5 group-hover:rotate-12 transition-transform" />
                    <span>Dashboard</span>
                  </Link>
                </div>
              ) : (
                <Link
                  to="/dash/login"
                  className="relative group px-4 py-2 rounded-lg bg-white/5 border border-white/10 hover:border-primary/50 transition-all overflow-hidden"
                >
                  <div className="absolute inset-0 bg-primary/10 opacity-0 group-hover:opacity-100 transition-opacity" />
                  <div className="relative flex items-center gap-2 text-[13px] font-bold text-white">
                    <Sparkles className="w-3.5 h-3.5 text-primary" />
                    Login
                  </div>
                </Link>
              )}

              <motion.a
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
                href="https://discord.com/oauth2/authorize?client_id=1542970562588975135&permissions=1669118160151&integration_type=0&scope=bot"
                target="_blank"
                rel="noopener noreferrer"
                className="btn-primary inline-flex items-center gap-2.5 !px-6 !py-2.5 !text-sm"
              >
                <Sparkles className="w-4 h-4" />
                <span>Bot einladen</span>
              </motion.a>
            </div>

            {/* Mobile Menu Button */}
            <button
              onClick={() => setIsMobileMenuOpen(!isMobileMenuOpen)}
              className="md:hidden p-2 text-white hover:bg-white/5 rounded-xl transition-colors"
            >
              {isMobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
            </button>
          </div>
        </nav>
      </div>

      {/* Mobile Menu */}
      <AnimatePresence>
        {isMobileMenuOpen && (
          <motion.div
            initial={{ opacity: 0, y: -20, scale: 0.95 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -20, scale: 0.95 }}
            className="md:hidden px-4 mt-4"
          >
            <div className="glass shadow-2xl rounded-[2.5rem] border border-white/10 p-4 flex flex-col gap-2">
              {[...mainLinks, ...dropdownLinks].map((link) => (
                <Link
                  key={link.label}
                  to={link.href}
                  onClick={() => setIsMobileMenuOpen(false)}
                  className={cn(
                    "text-base font-medium flex items-center gap-4 px-6 py-4 rounded-2xl transition-all",
                    location.pathname === link.href
                      ? "text-primary bg-primary/10"
                      : "text-muted-foreground hover:text-foreground hover:bg-white/5"
                  )}
                >
                  <link.icon className="w-5 h-5 opacity-70" />
                  {link.label}
                </Link>
              ))}
              <hr className="border-white/5 my-2" />
              {isAuthenticated ? (
                <>
                  <Link
                    to="/dash/profile"
                    onClick={() => setIsMobileMenuOpen(false)}
                    className="inline-flex items-center justify-center gap-3 bg-white/5 border border-white/10 text-white p-5 rounded-2xl text-center font-bold tracking-tight"
                  >
                    <IdCard className="w-5 h-5 text-primary" />
                    Web-Profil &amp; Badges
                  </Link>
                  <Link
                    to="/dash/user/settings"
                    onClick={() => setIsMobileMenuOpen(false)}
                    className="inline-flex items-center justify-center gap-3 bg-white/5 border border-white/10 text-white p-5 rounded-2xl text-center font-bold tracking-tight"
                  >
                    <User className="w-5 h-5 text-primary" />
                    Profil-Einstellungen
                  </Link>
                  <Link
                    to="/dash/settings"
                    onClick={() => setIsMobileMenuOpen(false)}
                    className="inline-flex items-center justify-center gap-3 bg-white/5 border border-white/10 text-white p-5 rounded-2xl text-center font-bold tracking-tight"
                  >
                    <LayoutDashboard className="w-5 h-5" />
                    Server Dashboard
                  </Link>
                </>
              ) : (
                <Link
                  to="/dash/login"
                  onClick={() => setIsMobileMenuOpen(false)}
                  className="inline-flex items-center justify-center gap-3 bg-white/5 border border-white/10 text-white p-5 rounded-2xl text-center font-bold tracking-tight"
                >
                  <Sparkles className="w-5 h-5 text-primary" />
                  Login
                </Link>
              )}
              <a
                href="https://discord.com/oauth2/authorize?client_id=1542970562588975135&permissions=1669118160151&integration_type=0&scope=bot"
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center justify-center gap-3 bg-primary text-white p-5 rounded-2xl text-center font-bold tracking-tight shadow-xl shadow-primary/20"
              >
                <Sparkles className="w-5 h-5" />
                Bot einladen
              </a>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.header>
  );
}
