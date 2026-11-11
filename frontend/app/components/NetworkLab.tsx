"use client";

/**
 * NetworkLab.tsx — live detections from the Docker lab sensor.
 *
 * The sensor captures real packets on the lab bridge (tcpdump), converts them
 * to CIC-IDS2017 flows with CICFlowMeter, and posts them to the proxy, which
 * scores each flow with the flow models. ARP-spoofing and DNS-tunnel alerts
 * come from packet rules on the sensor. Data: GET :5001/api/sensor/detections
 */

import React, { useCallback, useEffect, useRef, useState } from "react";
import axios from "axios";
import { Activity, Cpu, Network, Radio, ShieldAlert, Terminal, Trash2, WifiOff } from "lucide-react";

const PROXY_BASE = "http://127.0.0.1:5001";
const POLL_MS = 2000;

interface Detection {
    kind: string; detector: "ml" | "rule"; sensor: string; segment: string; time: string;
    src: string; dst: string; protocol: string; packets: number; label: string;
    confidence: number; risk: number; alert: boolean; reason?: string;
}
interface SensorInfo {
    sensor: string; iface?: string; segment_seconds?: number; segments?: number; flows?: number;
    rule_alerts?: number; post_errors?: number; last_seen: number; online: boolean;
}
interface Payload {
    sensors: SensorInfo[];
    counts: { flows: number; ml_alerts: number; rule_alerts: number; segments: number };
    alert_labels: Record<string, number>;
    items: Detection[];
    models: { loaded: boolean; error: string | null; manifest: { training_rows?: number; trained_at?: string } | null };
}

const shadowHard = "shadow-[3px_3px_0px_0px_#000]";

function riskCls(n: number) {
    if (n >= 80) return "bg-red-500 text-white";
    if (n >= 60) return "bg-orange-400 text-black";
    if (n >= 35) return "bg-yellow-300 text-black";
    return "bg-green-300 text-black";
}

function fmtTime(iso: string) {
    const d = new Date(iso);
    return isNaN(d.getTime()) ? iso : d.toLocaleTimeString([], { hour12: false });
}

export default function NetworkLab() {
    const [data, setData] = useState<Payload | null>(null);
    const [online, setOnline] = useState(true);
    const [alertsOnly, setAlertsOnly] = useState(true);
    const inFlight = useRef(false);

    const poll = useCallback(async () => {
        if (inFlight.current) return;
        inFlight.current = true;
        try {
            const r = await axios.get<Payload>(`${PROXY_BASE}/api/sensor/detections`, {
                params: { limit: 250, alerts_only: alertsOnly ? 1 : 0 }, timeout: 4000,
            });
            setData(r.data);
            setOnline(true);
        } catch {
            setOnline(false);
        } finally {
            inFlight.current = false;
        }
    }, [alertsOnly]);

    useEffect(() => { poll(); const id = setInterval(poll, POLL_MS); return () => clearInterval(id); }, [poll]);

    const clear = async () => { try { await axios.post(`${PROXY_BASE}/api/sensor/clear`); poll(); } catch { /* offline */ } };

    const sensor = data?.sensors?.[0];
    const counts = data?.counts ?? { flows: 0, ml_alerts: 0, rule_alerts: 0, segments: 0 };
    const labels = Object.entries(data?.alert_labels ?? {});
    const items = data?.items ?? [];

    return (
        <div className="max-w-7xl mx-auto px-4 py-6 space-y-5">
            {/* Header */}
            <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                    <h2 className="text-2xl font-extrabold text-black flex items-center gap-2">
                        <Network className="w-6 h-6" /> Network Lab
                    </h2>
                    <p className="text-sm text-black/60 font-medium mt-1 max-w-2xl">
                        Real packets from the Docker lab: nmap, hping3, slowhttptest, hydra, arpspoof and a DNS tunnel,
                        captured with tcpdump, turned into the 78 CIC-IDS2017 features by CICFlowMeter, scored by the RF + Isolation Forest.
                    </p>
                </div>
                <div className="flex flex-wrap gap-2 text-xs font-bold">
                    <span className={`px-3 py-1.5 border-2 border-black ${shadowHard} ${!online ? "bg-red-500 text-white" : sensor?.online ? "bg-green-400 text-black" : "bg-yellow-300 text-black"}`}>
                        {!online ? "PROXY OFFLINE" : sensor?.online ? `SENSOR LIVE · ${sensor.iface ?? "?"} · ${sensor.segment_seconds ?? "?"}s segments` : "NO SENSOR"}
                    </span>
                    <span className={`px-3 py-1.5 border-2 border-black ${shadowHard} ${data?.models?.loaded ? "bg-white text-black" : "bg-orange-400 text-black"}`}>
                        {data?.models?.loaded
                            ? `MODEL · ${(data.models.manifest?.training_rows ?? 0).toLocaleString()} CIC-IDS2017 rows`
                            : data?.models?.error ? "MODEL MISSING" : "MODEL LOADS ON FIRST FLOW"}
                    </span>
                </div>
            </div>

            {/* Pipeline strip */}
            <div className={`bg-white border-2 border-black ${shadowHard} px-4 py-3 flex flex-wrap items-center gap-2 text-xs font-bold text-black`}>
                {["attacker / client", "lab bridge (hub mode)", "tcpdump", "CICFlowMeter", "78 features", "RF + IF (ACG)", "dashboard"].map((s, i, a) => (
                    <React.Fragment key={s}>
                        <span className="px-2 py-1 border-2 border-black bg-[#faf7f2]">{s}</span>
                        {i < a.length - 1 && <span className="text-black/40">→</span>}
                    </React.Fragment>
                ))}
                <span className="ml-auto text-black/50 font-semibold">ARP + DNS-tunnel rules run on the packets</span>
            </div>

            {/* Stats */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                {[
                    { l: "Flows scored", v: counts.flows, icon: Activity, bg: "bg-white", fg: "text-black" },
                    { l: "ML alerts", v: counts.ml_alerts, icon: Cpu, bg: "bg-orange-400", fg: "text-black" },
                    { l: "Rule alerts", v: counts.rule_alerts, icon: ShieldAlert, bg: "bg-red-500", fg: "text-white" },
                    { l: "Segments", v: counts.segments, icon: Radio, bg: "bg-yellow-300", fg: "text-black" },
                ].map(s => (
                    <div key={s.l} className={`border-2 border-black px-4 py-4 ${s.bg} ${shadowHard}`}>
                        <span className={`text-[11px] font-extrabold uppercase tracking-widest ${s.fg} opacity-80 flex items-center gap-1.5`}>
                            <s.icon className="w-3.5 h-3.5" />{s.l}
                        </span>
                        <span className={`block text-3xl font-extrabold tabular-nums ${s.fg} mt-1`}>{s.v.toLocaleString()}</span>
                    </div>
                ))}
            </div>

            {/* Labels + controls */}
            <div className="flex flex-wrap items-center gap-2">
                {labels.length === 0 && <span className="text-xs font-bold text-black/50">No alerts yet.</span>}
                {labels.map(([k, v]) => (
                    <span key={k} className="text-xs font-bold px-2 py-1 border-2 border-black bg-white">{k} <span className="tabular-nums">{v}</span></span>
                ))}
                <div className="ml-auto flex gap-2">
                    <button onClick={() => setAlertsOnly(a => !a)}
                        className={`text-xs font-extrabold px-3 py-1.5 border-2 border-black ${shadowHard} ${alertsOnly ? "bg-black text-[#f5f0e8]" : "bg-white text-black"}`}>
                        {alertsOnly ? "ALERTS ONLY" : "ALL FLOWS"}
                    </button>
                    <button onClick={clear} className={`text-xs font-extrabold px-3 py-1.5 border-2 border-black bg-white text-black ${shadowHard} flex items-center gap-1`}>
                        <Trash2 className="w-3 h-3" /> CLEAR
                    </button>
                </div>
            </div>

            {/* Table */}
            <div className={`bg-white border-2 border-black ${shadowHard} overflow-x-auto`}>
                {items.length === 0 ? (
                    <div className="px-6 py-10 text-sm text-black">
                        <p className="font-extrabold flex items-center gap-2">
                            {online ? <Terminal className="w-4 h-4" /> : <WifiOff className="w-4 h-4" />}
                            {online ? "Waiting for the lab sensor" : "Start the backend: cd backend; python start_all.py"}
                        </p>
                        <pre className="mt-3 bg-[#faf7f2] border-2 border-black p-3 text-xs font-mono overflow-x-auto">{`python lab/run_lab.py --keep-up        # build the lab, run every attack, evaluate
docker compose -f lab/docker-compose.yml exec attacker /lab/attacks/portscan.sh`}</pre>
                    </div>
                ) : (
                    <table className="w-full text-xs">
                        <thead className="bg-black text-[#f5f0e8] uppercase tracking-wide">
                            <tr>
                                {["Time", "Detector", "Label", "Source", "Destination", "Proto", "Pkts", "Conf", "Risk"].map(h => (
                                    <th key={h} className="text-left px-3 py-2 font-extrabold whitespace-nowrap">{h}</th>
                                ))}
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-black/20">
                            {items.map((d, i) => (
                                <tr key={`${d.time}-${d.src}-${i}`} className={d.alert ? "bg-[#fff6ee]" : ""} title={d.reason || d.segment}>
                                    <td className="px-3 py-1.5 font-mono whitespace-nowrap">{fmtTime(d.time)}</td>
                                    <td className="px-3 py-1.5">
                                        <span className={`px-1.5 py-0.5 border-2 border-black font-bold ${d.detector === "rule" ? "bg-red-500 text-white" : "bg-white text-black"}`}>
                                            {d.detector.toUpperCase()}
                                        </span>
                                    </td>
                                    <td className="px-3 py-1.5 font-bold whitespace-nowrap">{d.label}</td>
                                    <td className="px-3 py-1.5 font-mono whitespace-nowrap">{d.src}</td>
                                    <td className="px-3 py-1.5 font-mono whitespace-nowrap max-w-[22rem] truncate">{d.dst}</td>
                                    <td className="px-3 py-1.5">{d.protocol}</td>
                                    <td className="px-3 py-1.5 tabular-nums">{d.packets}</td>
                                    <td className="px-3 py-1.5 tabular-nums">{(d.confidence * 100).toFixed(0)}%</td>
                                    <td className="px-3 py-1.5">
                                        <span className={`px-1.5 py-0.5 border-2 border-black font-bold tabular-nums ${riskCls(d.risk)}`}>{d.risk.toFixed(0)}</span>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                )}
            </div>

            <p className="text-xs text-black/50 font-medium">
                Live flows are cut at {sensor?.segment_seconds ?? 15}-second segment boundaries. The measured detection and
                false-positive rates in the README come from whole-run captures (eval/lab_eval.py), not from this view.
            </p>
        </div>
    );
}
