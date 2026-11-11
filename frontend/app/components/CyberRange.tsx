"use client";

/**
 * CyberRange.tsx — Sentinel IDS Attack Console
 * Neobrutalist UI: beige bg, Sora font, thick black borders, hard shadows
 */

import React, { useCallback, useEffect, useRef, useState } from "react";
import axios from "axios";
import {
    Activity, AlertTriangle, Bug, CheckCircle, ChevronDown, ChevronUp,
    ExternalLink, Globe, Key, Loader2, Lock, Server, Shield, ShieldOff,
    Skull, Square, Terminal, Wifi, WifiOff, XCircle, Zap,
} from "lucide-react";

// ─── Constants ─────────────────────────────────────────────────────────────

const PROXY_BASE = "http://127.0.0.1:5001";
const POLL_MS = 2500;

// ─── Types ─────────────────────────────────────────────────────────────────

type Severity = "critical" | "high" | "medium" | "low";
type IdsMode = "ACTIVE" | "PASSIVE";
type Decision = "BLOCK" | "FLAG" | "ALLOW";
type ActiveTab = "console" | "website" | "lab";

interface AttackDef { id: string; name: string; desc: string; severity: Severity }
interface CategoryDef { name: string; icon: React.ElementType; attacks: AttackDef[]; note?: string }
interface RunningAttack { id: string; type: string; started: string }
interface LogEntry {
    timestamp: string; src_ip: string; method: string; path: string;
    payload_preview: string; risk_score: number; heuristic_guess: string;
    decision: Decision; mode: IdsMode; source?: string;
}

// ─── Attack Catalogue ───────────────────────────────────────────────────────

const ATTACK_CATEGORIES: CategoryDef[] = [
    {
        name: "Network (HTTP)", icon: Server,
        note: "These are HTTP requests to the victim app, labelled with the attack name. Real SYN floods, ARP poisoning and DNS tunnels run in the Network Lab tab.",
        attacks: [
            { id: "DDOS_VOL", name: "HTTP GET Flood", desc: "Burst of HTTP GETs through the proxy", severity: "critical" },
            { id: "SYN_FLOOD", name: "SYN Flood (HTTP stand-in)", desc: "HTTP GETs only, no raw SYNs", severity: "critical" },
            { id: "IP_SPOOF", name: "IP Spoofing (HTTP stand-in)", desc: "HTTP GETs only, no forged IP headers", severity: "high" },
            { id: "ARP_SPOOF", name: "ARP Spoofing (HTTP stand-in)", desc: "JSON POST only, no ARP frames", severity: "high" },
            { id: "MITM", name: "MITM (HTTP stand-in)", desc: "JSON POST only, nothing is intercepted", severity: "high" },
        ]
    },
    {
        name: "Web Apps", icon: Globe, attacks: [
            { id: "SQLI", name: "SQL Injection", desc: "Database command execution", severity: "critical" },
            { id: "XSS", name: "XSS", desc: "Script injection into DOM", severity: "high" },
            { id: "CMD_INJ", name: "Command Injection", desc: "OS command via web app", severity: "critical" },
            { id: "SSRF", name: "SSRF", desc: "Force internal network requests", severity: "high" },
            { id: "XXE", name: "XXE", desc: "XML external entity injection", severity: "high" },
            { id: "PATH_TRAV", name: "Path Traversal", desc: "Arbitrary file read via ../", severity: "high" },
            { id: "DESER", name: "Deserialization", desc: "Insecure object deserialization", severity: "critical" },
        ]
    },
    {
        name: "Auth", icon: Key, attacks: [
            { id: "BRUTE", name: "Brute Force", desc: "Credential guessing attack", severity: "high" },
            { id: "CRED_STUFF", name: "Credential Stuffing", desc: "Leaked credential replay", severity: "high" },
            { id: "SESSION", name: "Session Hijacking", desc: "Steal / forge session tokens", severity: "critical" },
            { id: "TOKEN_REPLAY", name: "Token Replay", desc: "Reuse expired JWT / Bearer", severity: "high" },
        ]
    },
    {
        name: "Malware", icon: Skull, attacks: [
            { id: "C2_BEACON", name: "C2 Beacon", desc: "Command-and-control check-in", severity: "critical" },
            { id: "RANSOM", name: "Ransomware", desc: "File encryption + C2 check-in", severity: "critical" },
            { id: "FILELESS", name: "Fileless Malware", desc: "In-memory shellcode injection", severity: "critical" },
            { id: "DNS_TUNNEL", name: "DNS Tunneling (HTTP stand-in)", desc: "JSON POST only; real DNS tunnel: Network Lab", severity: "high" },
        ]
    },
];

// ─── Styling Maps (Neobrutalist) ─────────────────────────────────────────────

const SEV_CLS: Record<Severity, string> = {
    critical: "bg-red-500 text-white border-2 border-black font-bold",
    high: "bg-orange-400 text-black border-2 border-black font-bold",
    medium: "bg-yellow-300 text-black border-2 border-black font-bold",
    low: "bg-blue-300 text-black border-2 border-black font-bold",
};

const DEC_CFG: Record<Decision, { bg: string; badge: string; text: string }> = {
    BLOCK: { bg: "bg-red-100", badge: "bg-red-500 text-white border-2 border-black", text: "text-red-700" },
    FLAG: { bg: "bg-yellow-50", badge: "bg-yellow-400 text-black border-2 border-black", text: "text-yellow-700" },
    ALLOW: { bg: "", badge: "bg-green-400 text-black border-2 border-black", text: "text-green-700" },
};

function riskColor(n: number) {
    if (n >= 80) return "text-red-600 font-extrabold";
    if (n >= 60) return "text-orange-600 font-bold";
    if (n >= 35) return "text-yellow-600 font-bold";
    return "text-green-600 font-semibold";
}

function errMsg(e: unknown) {
    if (axios.isAxiosError(e)) {
        if (e.response?.data?.error === "Blocked by Sentinel IDS")
            return `🚫 Blocked by IDS (risk=${e.response.data.risk_score ?? "?"})`;
        return e.response?.data?.error ?? e.message;
    }
    return e instanceof Error ? e.message : String(e);
}

// ─── Lab Definitions ────────────────────────────────────────────────────────

interface LabDef { id: string; label: string; endpoint: string; field: string; placeholder: string; presets: string[] }

const LAB_DEFS: LabDef[] = [
    {
        id: "sqli", label: "SQL Injection", endpoint: "/login", field: "username", placeholder: "' OR '1'='1",
        presets: ["' OR '1'='1", "admin' --", "' UNION SELECT 1,2,3--"]
    },
    {
        id: "xss", label: "XSS", endpoint: "/comments", field: "comment", placeholder: "<script>alert('XSS')</script>",
        presets: ["<script>alert('XSS')</script>", "<img src=x onerror=alert(1)>", "<svg onload=alert(1)>"]
    },
    {
        id: "cmd", label: "Command Injection", endpoint: "/api/exec", field: "input", placeholder: "127.0.0.1; cat /etc/passwd",
        presets: ["127.0.0.1; cat /etc/passwd", "google.com | ls -la", "1.1.1.1 && whoami"]
    },
    {
        id: "ssrf", label: "SSRF", endpoint: "/api/fetch", field: "url", placeholder: "http://169.254.169.254/latest/meta-data/",
        presets: ["http://127.0.0.1:22", "http://169.254.169.254/latest/meta-data/", "http://192.168.1.1/admin"]
    },
    {
        id: "brute", label: "Brute Force", endpoint: "/api/admin", field: "password", placeholder: "password123",
        presets: ["admin", "password", "123456", "letmein"]
    },
    {
        id: "file", label: "Path Traversal", endpoint: "/api/file", field: "path", placeholder: "../../../../etc/passwd",
        presets: ["../../../../etc/passwd", "..\\..\\windows\\system32\\config\\sam"]
    },
];

// ═══════════════════════════════════════════════════════════════════════════
// COMPONENT
// ═══════════════════════════════════════════════════════════════════════════

export default function CyberRange() {
    const [tab, setTab] = useState<ActiveTab>("console");
    const [isOnline, setIsOnline] = useState(true);
    const [idsMode, setIdsMode] = useState<IdsMode>("PASSIVE");
    const [logs, setLogs] = useState<LogEntry[]>([]);
    const [running, setRunning] = useState<RunningAttack[]>([]);
    const [launchingId, setLaunchingId] = useState<string | null>(null);
    const [stoppingId, setStoppingId] = useState<string | null>(null);
    const [feedback, setFeedback] = useState<{ ok: boolean; msg: string } | null>(null);
    const [openCat, setOpenCat] = useState<string | null>("Web Apps");

    // Victim website embed
    const [victimPage, setVictimPage] = useState<"home" | "shop" | "dashboard">("home");
    const iframeRef = useRef<HTMLIFrameElement>(null);

    // Lab
    const [labDef, setLabDef] = useState<LabDef>(LAB_DEFS[0]);
    const [labInput, setLabInput] = useState("");
    const [labRes, setLabRes] = useState<object | null>(null);
    const [labLoading, setLabLoading] = useState(false);
    const [labError, setLabError] = useState<string | null>(null);

    const inFlight = useRef(false);

    // ── Poll ────────────────────────────────────────────────────────────────
    const pollAll = useCallback(async () => {
        if (inFlight.current) return;
        inFlight.current = true;
        try {
            const [logR, runR, cfgR] = await Promise.all([
                axios.get<LogEntry[]>(`${PROXY_BASE}/api/logs?limit=120`, { timeout: 4000 }),
                axios.get<RunningAttack[]>(`${PROXY_BASE}/api/running_attacks`, { timeout: 4000 }),
                axios.get<{ mode: IdsMode }>(`${PROXY_BASE}/api/config`, { timeout: 4000 }),
            ]);
            setLogs(Array.isArray(logR.data) ? logR.data : []);
            setRunning(Array.isArray(runR.data) ? runR.data : []);
            if (cfgR.data?.mode === "ACTIVE" || cfgR.data?.mode === "PASSIVE") setIdsMode(cfgR.data.mode);
            setIsOnline(true);
        } catch { setIsOnline(false); }
        finally { inFlight.current = false; }
    }, []);

    useEffect(() => { pollAll(); const id = setInterval(pollAll, POLL_MS); return () => clearInterval(id); }, [pollAll]);

    // ── Flash helper ────────────────────────────────────────────────────────
    const flash = (ok: boolean, msg: string, ms = ok ? 3000 : 5000) => {
        setFeedback({ ok, msg });
        setTimeout(() => setFeedback(null), ms);
    };

    // ── Launch ──────────────────────────────────────────────────────────────
    const launchAttack = useCallback(async (id: string) => {
        if (!isOnline || launchingId) return;
        setLaunchingId(id);
        try {
            await axios.post(`${PROXY_BASE}/api/simulate_attack`, { type: id }, { timeout: 10000 });
            flash(true, `${id} simulation started`);
        } catch (e) { flash(false, errMsg(e)); }
        finally { setLaunchingId(null); pollAll(); }
    }, [isOnline, launchingId, pollAll]);

    // ── Stop ────────────────────────────────────────────────────────────────
    const stopAttack = useCallback(async (id?: string) => {
        setStoppingId(id ?? "all");
        try { await axios.post(`${PROXY_BASE}/api/stop_attack`, id ? { id } : {}, { timeout: 6000 }); }
        catch { /* non-critical */ }
        finally { setStoppingId(null); pollAll(); }
    }, [pollAll]);

    // ── Toggle mode ─────────────────────────────────────────────────────────
    const toggleMode = async () => {
        const next: IdsMode = idsMode === "ACTIVE" ? "PASSIVE" : "ACTIVE";
        try { await axios.post(`${PROXY_BASE}/api/config`, { mode: next }, { timeout: 4000 }); setIdsMode(next); }
        catch { flash(false, "Cannot reach proxy"); }
    };

    // ── Reset ───────────────────────────────────────────────────────────────
    const resetAll = async () => {
        try { await axios.post(`${PROXY_BASE}/api/reset`, {}, { timeout: 6000 }); setLogs([]); setRunning([]); flash(true, "Reset complete"); }
        catch { flash(false, "Reset failed"); }
    };

    // ── Lab submit ──────────────────────────────────────────────────────────
    const submitLab = useCallback(async () => {
        if (!labInput.trim()) return;
        setLabLoading(true); setLabError(null); setLabRes(null);
        let body: Record<string, string> = {};
        if (labDef.id === "sqli") body = { username: labInput, password: "test" };
        else if (labDef.id === "xss") body = { comment: labInput, author: "Attacker" };
        else if (labDef.id === "cmd") body = { cmd: "ping", input: labInput };
        else if (labDef.id === "ssrf") body = { url: labInput };
        else if (labDef.id === "brute") body = { username: "admin", password: labInput };
        else if (labDef.id === "file") body = { path: labInput };
        try {
            const r = await axios.post(`${PROXY_BASE}${labDef.endpoint}`, body, { timeout: 6000 });
            setLabRes(r.data);
        } catch (e) {
            if (axios.isAxiosError(e) && e.response) setLabRes(e.response.data);
            else setLabError(errMsg(e));
        } finally { setLabLoading(false); }
    }, [labDef, labInput]);

    // ── Stats ───────────────────────────────────────────────────────────────
    const blocked = logs.filter(l => l.decision === "BLOCK").length;
    const flagged = logs.filter(l => l.decision === "FLAG").length;
    const allowed = logs.filter(l => l.decision === "ALLOW").length;

    const victimPageUrls: Record<typeof victimPage, string> = {
        home: `${PROXY_BASE}/`,
        shop: `${PROXY_BASE}/shop`,
        dashboard: `${PROXY_BASE}/dashboard`,
    };

    // ─── Shared button styles ───────────────────────────────────────────────
    const btnBase = "border-2 border-black font-bold transition-all active:translate-x-[2px] active:translate-y-[2px] active:shadow-none";
    const shadowHard = "shadow-[3px_3px_0px_0px_#000]";
    const shadowHardSm = "shadow-[2px_2px_0px_0px_#000]";

    // ─── RENDER ─────────────────────────────────────────────────────────────
    return (
        <div className="min-h-screen text-black font-['Sora',sans-serif]" style={{ background: "#f5f0e8" }}>
            <style>{`@import url('https://fonts.googleapis.com/css2?family=Sora:wght@400;600;700;800&display=swap');`}</style>

            {/* ── Top bar ─────────────────────────────────────────────────────── */}
            <div className="sticky top-0 z-30 border-b-4 border-black bg-[#f5f0e8]">
                <div className="max-w-7xl mx-auto px-4 py-3 flex flex-wrap items-center gap-3">

                    <div className="flex items-center gap-2 mr-4">
                        <div className={`p-1 border-2 border-black ${shadowHardSm} bg-black`}>
                            <Shield className="w-5 h-5 text-[#f5f0e8]" />
                        </div>
                        <span className="font-extrabold text-black text-lg tracking-tight">CYBER RANGE</span>
                        <span className="text-xs font-semibold text-black/50 uppercase tracking-widest">/ Sentinel IDS</span>
                    </div>

                    {isOnline
                        ? <span className={`flex items-center gap-1.5 text-xs font-bold px-2 py-1 bg-green-400 border-2 border-black ${shadowHardSm}`}>
                            <Wifi className="w-3.5 h-3.5" />PROXY ONLINE
                        </span>
                        : <span className={`flex items-center gap-1.5 text-xs font-bold px-2 py-1 bg-red-500 text-white border-2 border-black ${shadowHardSm} animate-pulse`}>
                            <WifiOff className="w-3.5 h-3.5" />OFFLINE — restart start_all.py
                        </span>
                    }

                    <button onClick={toggleMode} disabled={!isOnline}
                        className={`ml-auto flex items-center gap-1.5 px-3 py-1.5 text-xs font-extrabold ${btnBase} ${shadowHard} ${idsMode === "ACTIVE"
                                ? "bg-red-500 text-white hover:bg-red-400"
                                : "bg-[#f5f0e8] text-black hover:bg-yellow-200"
                            } disabled:opacity-40 disabled:cursor-not-allowed`}>
                        {idsMode === "ACTIVE" ? <Lock className="w-3.5 h-3.5" /> : <ShieldOff className="w-3.5 h-3.5" />}
                        {idsMode === "ACTIVE" ? "ACTIVE – BLOCKING" : "PASSIVE – LOGGING"}
                    </button>

                    {running.length > 0 && (
                        <span className={`flex items-center gap-1.5 text-xs font-bold px-2 py-1 bg-orange-400 border-2 border-black ${shadowHardSm}`}>
                            <Zap className="w-3 h-3 animate-pulse" />{running.length} RUNNING
                        </span>
                    )}

                    {running.length > 0 && (
                        <button onClick={() => stopAttack()} disabled={stoppingId === "all"}
                            className={`flex items-center gap-1.5 text-xs px-3 py-1.5 bg-red-500 text-white ${btnBase} ${shadowHard} hover:bg-red-400`}>
                            {stoppingId === "all" ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Square className="w-3.5 h-3.5" />}STOP ALL
                        </button>
                    )}

                    <button onClick={resetAll}
                        className={`text-xs px-3 py-1.5 bg-[#f5f0e8] ${btnBase} ${shadowHard} hover:bg-yellow-100`}>
                        RESET
                    </button>
                </div>

                {/* Tabs */}
                <div className="max-w-7xl mx-auto px-4 flex gap-0 border-t-2 border-black">
                    {(["console", "website", "lab"] as ActiveTab[]).map(t => (
                        <button key={t} onClick={() => setTab(t)}
                            className={`px-5 py-2.5 text-xs font-extrabold uppercase tracking-widest border-r-2 border-black transition-all ${tab === t
                                    ? "bg-black text-[#f5f0e8]"
                                    : "bg-[#f5f0e8] text-black hover:bg-yellow-100"
                                }`}>
                            {t === "console" ? "⚡ Attack Console" : t === "website" ? "🌐 Victim Website" : "🔬 Interactive Lab"}
                        </button>
                    ))}
                </div>
            </div>

            {/* ── Flash ───────────────────────────────────────────────────────── */}
            {feedback && (
                <div className={`max-w-7xl mx-auto mt-4 mx-4 px-4 py-3 text-sm font-bold flex items-center gap-2 border-2 border-black ${shadowHard} ${feedback.ok ? "bg-green-400 text-black" : "bg-red-500 text-white"
                    }`} style={{ marginLeft: "1rem", marginRight: "1rem" }}>
                    {feedback.ok ? <CheckCircle className="w-4 h-4" /> : <XCircle className="w-4 h-4" />}
                    {feedback.msg}
                </div>
            )}

            {/* ═══════════════════ ATTACK CONSOLE TAB ═══════════════════════════ */}
            {tab === "console" && (
                <div className="max-w-7xl mx-auto px-4 py-6 grid grid-cols-1 lg:grid-cols-3 gap-6">

                    {/* Launcher */}
                    <div className="lg:col-span-1 space-y-3">
                        <h2 className="text-xs font-extrabold text-black uppercase tracking-widest mb-4 flex items-center gap-2">
                            <Bug className="w-3.5 h-3.5" /> ATTACK LAUNCHER
                        </h2>
                        {ATTACK_CATEGORIES.map(cat => {
                            const Icon = cat.icon;
                            const open = openCat === cat.name;
                            return (
                                <div key={cat.name} className={`border-2 border-black overflow-hidden ${shadowHard} bg-white`}>
                                    <button onClick={() => setOpenCat(open ? null : cat.name)}
                                        className={`w-full flex items-center justify-between px-4 py-3 font-extrabold uppercase tracking-wide text-sm transition-all ${open ? "bg-black text-[#f5f0e8]" : "bg-white text-black hover:bg-yellow-50"
                                            }`}>
                                        <span className="flex items-center gap-2">
                                            <Icon className="w-4 h-4" />{cat.name}
                                            <span className={`text-[10px] px-1.5 py-0.5 border font-bold ${open ? "border-[#f5f0e8] text-[#f5f0e8]" : "border-black text-black"}`}>
                                                {cat.attacks.length}
                                            </span>
                                        </span>
                                        {open ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                                    </button>
                                    {open && (
                                        <div className="border-t-2 border-black divide-y-2 divide-black">
                                            {cat.note && <p className="px-4 py-2 text-xs font-bold bg-yellow-100 text-black">{cat.note}</p>}
                                            {cat.attacks.map(atk => {
                                                const isRunning = running.some(r => r.type === atk.id);
                                                const isLaunching = launchingId === atk.id;
                                                return (
                                                    <div key={atk.id} className="flex items-start gap-3 px-4 py-3 bg-[#faf7f2] hover:bg-yellow-50 transition-colors">
                                                        <div className="flex-1 min-w-0">
                                                            <div className="flex items-center gap-2 flex-wrap">
                                                                <span className="text-sm font-bold text-black">{atk.name}</span>
                                                                <span className={`text-[10px] px-1.5 py-0.5 rounded-none ${SEV_CLS[atk.severity]}`}>{atk.severity.toUpperCase()}</span>
                                                                {isRunning && <span className="text-[10px] px-1.5 py-0.5 bg-orange-400 text-black border-2 border-black font-bold animate-pulse">LIVE</span>}
                                                            </div>
                                                            <p className="text-xs text-black/50 mt-0.5 font-medium">{atk.desc}</p>
                                                        </div>
                                                        <button onClick={() => launchAttack(atk.id)} disabled={!isOnline || !!launchingId}
                                                            className={`flex-shrink-0 flex items-center gap-1 px-3 py-1.5 text-xs font-extrabold border-2 border-black transition-all active:translate-x-[1px] active:translate-y-[1px] active:shadow-none ${shadowHardSm} ${isLaunching ? "bg-orange-400 text-black"
                                                                    : isRunning ? "bg-green-400 text-black"
                                                                        : "bg-black text-[#f5f0e8] hover:bg-zinc-800"
                                                                } disabled:opacity-40 disabled:cursor-not-allowed`}>
                                                            {isLaunching ? <Loader2 className="w-3 h-3 animate-spin" /> : <Zap className="w-3 h-3" />}
                                                            {isLaunching ? "…" : isRunning ? "LIVE" : "LAUNCH"}
                                                        </button>
                                                    </div>
                                                );
                                            })}
                                        </div>
                                    )}
                                </div>
                            );
                        })}
                    </div>

                    {/* Monitor */}
                    <div className="lg:col-span-2 space-y-4">
                        {/* Stats */}
                        <div className="grid grid-cols-3 gap-3">
                            {[
                                { l: "BLOCKED", v: blocked, bg: "bg-red-500", fg: "text-white" },
                                { l: "FLAGGED", v: flagged, bg: "bg-yellow-400", fg: "text-black" },
                                { l: "ALLOWED", v: allowed, bg: "bg-green-400", fg: "text-black" },
                            ].map(s => (
                                <div key={s.l} className={`border-2 border-black px-4 py-4 flex flex-col ${s.bg} ${shadowHard}`}>
                                    <span className={`text-[11px] font-extrabold uppercase tracking-widest ${s.fg} opacity-80`}>{s.l}</span>
                                    <span className={`text-3xl font-extrabold tabular-nums ${s.fg} mt-1`}>{s.v}</span>
                                </div>
                            ))}
                        </div>

                        {/* Running chips */}
                        {running.length > 0 && (
                            <div className={`bg-orange-400 border-2 border-black px-4 py-3 ${shadowHard}`}>
                                <h3 className="text-xs font-extrabold text-black uppercase mb-2 flex items-center gap-2">
                                    <Activity className="w-3.5 h-3.5 animate-pulse" />ACTIVE SIMULATIONS
                                </h3>
                                <div className="flex flex-wrap gap-2">
                                    {running.map(r => (
                                        <span key={r.id} className="flex items-center gap-1.5 text-xs bg-black text-[#f5f0e8] border-2 border-black px-2 py-1 font-bold">
                                            {r.type}
                                            <button onClick={() => stopAttack(r.id)} disabled={stoppingId === r.id}
                                                className="ml-1 hover:text-red-400">
                                                {stoppingId === r.id ? <Loader2 className="w-2.5 h-2.5 animate-spin" /> : <XCircle className="w-2.5 h-2.5" />}
                                            </button>
                                        </span>
                                    ))}
                                </div>
                            </div>
                        )}

                        {/* Log table */}
                        <div className={`border-2 border-black overflow-hidden bg-white ${shadowHard}`}>
                            <div className="border-b-2 border-black px-4 py-2.5 flex items-center justify-between bg-black">
                                <h3 className="text-xs font-extrabold text-[#f5f0e8] uppercase tracking-widest flex items-center gap-2">
                                    <Activity className="w-3.5 h-3.5" />
                                    LIVE TRAFFIC LOG <span className="opacity-60 font-normal normal-case tracking-normal">({logs.length})</span>
                                </h3>
                                <span className="text-[10px] text-[#f5f0e8]/50 font-semibold">every {POLL_MS / 1000}s</span>
                            </div>
                            <div className="overflow-auto max-h-[520px]">
                                {logs.length === 0 ? (
                                    <div className="flex flex-col items-center justify-center py-16 text-black/30">
                                        <Shield className="w-8 h-8 mb-3" />
                                        <p className="text-sm font-semibold">No traffic yet — launch an attack or browse the Victim Website tab</p>
                                    </div>
                                ) : (
                                    <table className="w-full text-xs font-['Sora',sans-serif]">
                                        <thead className="sticky top-0 bg-[#f5f0e8] border-b-2 border-black">
                                            <tr className="text-black text-[11px] uppercase tracking-wider font-extrabold">
                                                <th className="px-3 py-2 text-left">Time</th>
                                                <th className="px-3 py-2 text-left">M</th>
                                                <th className="px-3 py-2 text-left">Path</th>
                                                <th className="px-3 py-2 text-left">Label</th>
                                                <th className="px-3 py-2 text-right">Risk</th>
                                                <th className="px-3 py-2 text-center">Decision</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            {logs.map((log, i) => {
                                                const dc = DEC_CFG[log.decision] ?? DEC_CFG.ALLOW;
                                                const t = log.timestamp ? new Date(log.timestamp).toLocaleTimeString() : "—";
                                                const src = log.source === "victim_direct" ? "🔴" : "";
                                                return (
                                                    <tr key={i} className={`border-b border-black/10 hover:bg-yellow-50 transition-colors ${dc.bg}`}>
                                                        <td className="px-3 py-1.5 text-black/50 whitespace-nowrap font-medium">{t}</td>
                                                        <td className="px-3 py-1.5 text-black/70 font-bold">{log.method}</td>
                                                        <td className="px-3 py-1.5 text-black font-medium max-w-[130px] truncate" title={log.path}>{src}/{log.path}</td>
                                                        <td className="px-3 py-1.5 text-black/60 max-w-[100px] truncate font-medium">{log.heuristic_guess || "—"}</td>
                                                        <td className={`px-3 py-1.5 text-right tabular-nums ${riskColor(log.risk_score)}`}>{log.risk_score ?? 0}</td>
                                                        <td className="px-3 py-1.5 text-center">
                                                            <span className={`inline-block px-2 py-0.5 text-[10px] font-extrabold uppercase ${dc.badge}`}>{log.decision}</span>
                                                        </td>
                                                    </tr>
                                                );
                                            })}
                                        </tbody>
                                    </table>
                                )}
                            </div>
                        </div>

                        {/* Legend */}
                        <div className="text-[10px] text-black/40 flex gap-4 font-semibold uppercase tracking-wider">
                            <span>🔴 = direct victim hit (bypassed proxy)</span>
                            <span>Red row = BLOCKED</span>
                            <span>Yellow row = FLAGGED</span>
                        </div>
                    </div>
                </div>
            )}

            {/* ═══════════════════ VICTIM WEBSITE TAB ══════════════════════════ */}
            {tab === "website" && (
                <div className="max-w-7xl mx-auto px-4 py-6">
                    <div className="mb-4 flex flex-wrap items-center gap-3">
                        <h2 className="text-sm font-extrabold text-black flex items-center gap-2 uppercase">
                            <Globe className="w-4 h-4" /> SecureBank & ShopX — Victim Website
                        </h2>
                        <span className="text-xs font-semibold text-black/50">(All interactions flow through IDS proxy at :5001)</span>

                        <div className="flex gap-2 ml-auto">
                            {(["home", "shop", "dashboard"] as const).map(p => (
                                <button key={p} onClick={() => setVictimPage(p)}
                                    className={`px-3 py-1.5 text-xs font-extrabold border-2 border-black transition-all ${shadowHardSm} capitalize ${victimPage === p
                                            ? "bg-black text-[#f5f0e8]"
                                            : "bg-[#f5f0e8] text-black hover:bg-yellow-100"
                                        }`}>
                                    {p === "home" ? "🏦 Home" : p === "shop" ? "🛒 Shop" : "📊 Dashboard"}
                                </button>
                            ))}
                            <a href={victimPageUrls[victimPage]} target="_blank" rel="noreferrer"
                                className={`flex items-center gap-1 px-3 py-1.5 text-xs font-bold border-2 border-black ${shadowHardSm} bg-[#f5f0e8] hover:bg-yellow-100`}>
                                <ExternalLink className="w-3 h-3" />OPEN
                            </a>
                        </div>
                    </div>

                    <div className={`border-2 border-black overflow-hidden ${shadowHard}`} style={{ height: "75vh" }}>
                        <div className="bg-black border-b-2 border-black px-4 py-2 flex items-center gap-3">
                            <div className="flex gap-1.5">
                                <div className="w-3 h-3 rounded-full bg-red-500 border border-white/30" />
                                <div className="w-3 h-3 rounded-full bg-yellow-400 border border-white/30" />
                                <div className="w-3 h-3 rounded-full bg-green-400 border border-white/30" />
                            </div>
                            <span className="text-xs text-[#f5f0e8]/70 font-mono font-semibold">{victimPageUrls[victimPage]}</span>
                            <span className="ml-auto text-[10px] text-[#f5f0e8]/40 font-bold uppercase tracking-wider">✓ Routed through Sentinel IDS :5001</span>
                        </div>
                        <iframe
                            ref={iframeRef}
                            src={victimPageUrls[victimPage]}
                            title="Victim Website"
                            className="w-full"
                            style={{ height: "calc(75vh - 44px)", border: "none", background: "#f5f0e8" }}
                            sandbox="allow-scripts allow-forms allow-same-origin allow-popups"
                        />
                    </div>

                    <div className="mt-2 text-[11px] text-black/40 font-semibold">
                        Every form submission in the iframe above is inspected by the IDS proxy. Watch the Attack Console tab for live detections.
                    </div>
                </div>
            )}

            {/* ═══════════════════ INTERACTIVE LAB TAB ════════════════════════ */}
            {tab === "lab" && (
                <div className="max-w-4xl mx-auto px-4 py-8">
                    <div className="mb-6">
                        <h2 className="text-base font-extrabold text-black flex items-center gap-2 uppercase">
                            <Terminal className="w-4 h-4" /> Interactive Vulnerability Lab
                        </h2>
                        <p className="text-xs text-black/50 mt-1 font-medium">
                            All requests go <strong className="text-black">through the IDS proxy at :5001</strong> — watch for BLOCK responses and check the Attack Console.
                        </p>
                    </div>

                    {/* Test selector */}
                    <div className="flex flex-wrap gap-2 mb-5">
                        {LAB_DEFS.map(ld => (
                            <button key={ld.id} onClick={() => { setLabDef(ld); setLabRes(null); setLabError(null); setLabInput(""); }}
                                className={`px-3 py-1.5 text-xs font-extrabold border-2 border-black transition-all ${shadowHardSm} ${labDef.id === ld.id
                                        ? "bg-black text-[#f5f0e8]"
                                        : "bg-[#f5f0e8] text-black hover:bg-yellow-100"
                                    }`}>
                                {ld.label}
                            </button>
                        ))}
                    </div>

                    <div className={`bg-white border-2 border-black p-5 space-y-4 ${shadowHard}`}>
                        <div className="flex flex-col gap-1">
                            <label className="text-xs font-extrabold text-black uppercase tracking-wider">
                                {labDef.field === "url" ? "Target URL" : labDef.field === "password" ? "Password to try" : labDef.field === "path" ? "File path" : "Payload"}
                            </label>
                            <div className="flex gap-2">
                                <input value={labInput} onChange={e => setLabInput(e.target.value)}
                                    onKeyDown={e => e.key === "Enter" && submitLab()}
                                    placeholder={labDef.placeholder}
                                    className="flex-1 bg-[#f5f0e8] border-2 border-black px-3 py-2 text-sm text-black placeholder:text-black/30 focus:outline-none focus:bg-yellow-50 font-mono" />
                                <button onClick={submitLab} disabled={labLoading || !labInput.trim()}
                                    className={`flex items-center gap-2 px-4 py-2 bg-black text-[#f5f0e8] text-sm font-extrabold border-2 border-black ${shadowHard} hover:bg-zinc-800 disabled:opacity-40 disabled:cursor-not-allowed transition-all active:translate-x-[2px] active:translate-y-[2px] active:shadow-none`}>
                                    {labLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Zap className="w-4 h-4" />}
                                    RUN
                                </button>
                            </div>
                        </div>

                        {/* Presets */}
                        <div className="flex flex-wrap gap-2">
                            <span className="text-xs text-black/40 self-center font-bold uppercase">Try:</span>
                            {labDef.presets.map(p => (
                                <button key={p} onClick={() => setLabInput(p)}
                                    className={`text-xs border-2 border-black text-black px-2 py-1 font-mono font-bold max-w-[220px] truncate bg-[#f5f0e8] hover:bg-yellow-100 ${shadowHardSm} transition-all active:translate-x-[1px] active:translate-y-[1px] active:shadow-none`}
                                    title={p}>{p.length > 30 ? p.slice(0, 30) + "…" : p}</button>
                            ))}
                        </div>

                        {/* Endpoint info */}
                        <div className="text-[10px] text-black/50 bg-[#f5f0e8] border-2 border-black px-3 py-2 font-mono font-bold">
                            POST {PROXY_BASE}{labDef.endpoint}  →  IDS inspects  →  Victim :6060/{labDef.endpoint.replace("/", "")}
                        </div>

                        {/* Error */}
                        {labError && (
                            <div className={`flex items-start gap-2 bg-red-500 border-2 border-black text-white p-3 text-sm font-bold ${shadowHard}`}>
                                <AlertTriangle className="w-4 h-4 mt-0.5 flex-shrink-0" />{labError}
                            </div>
                        )}

                        {/* Result */}
                        {labRes && (() => {
                            const r = labRes as Record<string, unknown>;
                            const isBlocked = r.error === "Blocked by Sentinel IDS";
                            const isBreach = Boolean(r.breach || r.xss_triggered || r.injection_triggered || r.ssrf_triggered || r.hijacked || r.traversal_triggered);
                            return (
                                <div>
                                    {isBlocked && (
                                        <div className={`flex items-center gap-2 bg-black text-[#f5f0e8] text-xs px-3 py-2 font-extrabold border-2 border-black uppercase`}>
                                            <Shield className="w-3.5 h-3.5" />🚫 BLOCKED by IDS — risk score: {String(r.risk_score ?? "?")}
                                        </div>
                                    )}
                                    {!isBlocked && isBreach && (
                                        <div className={`flex items-center gap-2 bg-red-500 text-white text-xs px-3 py-2 font-extrabold border-2 border-black uppercase`}>
                                            <AlertTriangle className="w-3.5 h-3.5" />⚠️ VULNERABILITY TRIGGERED — IDS should have caught this!
                                        </div>
                                    )}
                                    {!isBlocked && !isBreach && (
                                        <div className={`flex items-center gap-2 bg-green-400 text-black text-xs px-3 py-2 font-extrabold border-2 border-black uppercase`}>
                                            <CheckCircle className="w-3.5 h-3.5" />✅ ALLOWED by IDS — clean payload
                                        </div>
                                    )}
                                    <pre className={`bg-[#f5f0e8] border-2 border-t-0 border-black text-black/80 text-xs overflow-auto p-4 max-h-64 font-mono`}>
                                        {JSON.stringify(labRes, null, 2)}
                                    </pre>
                                </div>
                            );
                        })()}
                    </div>
                </div>
            )}

        </div>
    );
}
