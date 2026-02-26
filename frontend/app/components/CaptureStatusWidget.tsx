"use client";
import React, { useEffect, useState, useCallback, useRef } from 'react';
import axios from 'axios';
import { Radio, Square, AlertTriangle, ExternalLink, X, Wifi, WifiOff } from 'lucide-react';

type CaptureState = 'idle' | 'elevating' | 'running' | 'error' | 'offline';

interface StatusData {
    running: boolean;
    message: string;
    flows?: number;
    packets?: number;
    rate_fps?: number;
    error?: string;
    npcap_installed?: boolean;
    stale?: boolean;
}

const PROXY_BASE = 'http://127.0.0.1:5001';
const POLL_MS = 8000;   // 8 s — much gentler than 4 s
const START_TIMEOUT = 15000;
const UAC_TIMEOUT = 45000;

export function CaptureStatusWidget() {
    const [status, setStatus] = useState<StatusData>({ running: false, message: 'Not started', npcap_installed: true });
    const [captureState, setCaptureState] = useState<CaptureState>('idle');
    const [errorMsg, setErrorMsg] = useState('');

    // Refs so poll callback never has stale closures
    const stateRef = useRef<CaptureState>('idle');
    const uacTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
    const pollIntervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

    const setState = (s: CaptureState) => {
        stateRef.current = s;
        setCaptureState(s);
    };

    const cancelUacTimeout = () => {
        if (uacTimeoutRef.current) {
            clearTimeout(uacTimeoutRef.current);
            uacTimeoutRef.current = null;
        }
    };

    // ── Polling ────────────────────────────────────────────────────────────────
    const fetchStatus = useCallback(async () => {
        try {
            const res = await axios.get<StatusData>(`${PROXY_BASE}/api/capture/status`, { timeout: 6000 });
            const data = res.data;
            setStatus(data);

            const cur = stateRef.current;

            if (data.running) {
                cancelUacTimeout();
                if (cur !== 'running') {
                    console.log('[CaptureWidget] → RUNNING');
                    setState('running');
                }
            } else if (cur === 'elevating') {
                if (data.error && data.error !== '') {
                    cancelUacTimeout();
                    console.warn(`[CaptureWidget] Helper error: ${data.error}`);
                    setState('error');
                    setErrorMsg(data.message || 'Capture failed');
                }
                // else still waiting for UAC — do nothing
            } else if (cur === 'running' && !data.running) {
                console.warn('[CaptureWidget] Helper stopped unexpectedly → idle');
                setState('idle');
            } else if (cur === 'offline') {
                // Proxy came back online
                setState('idle');
            }
        } catch (err: any) {
            // Only log at debug level — don't spam console
            if (err.code !== 'ECONNABORTED' && err.code !== 'ERR_NETWORK') {
                console.warn('[CaptureWidget] poll error:', err.code || err.message);
            }
            // If proxy is completely unreachable, mark offline
            if (err.code === 'ERR_NETWORK' || err.code === 'ECONNREFUSED') {
                if (stateRef.current !== 'offline') setState('offline');
            }
        }
    }, []);

    useEffect(() => {
        fetchStatus();
        pollIntervalRef.current = setInterval(fetchStatus, POLL_MS);
        return () => {
            if (pollIntervalRef.current) clearInterval(pollIntervalRef.current);
            cancelUacTimeout();
        };
    }, [fetchStatus]);

    // ── Handlers ───────────────────────────────────────────────────────────────
    const handleStart = async () => {
        setErrorMsg('');
        setState('elevating');
        cancelUacTimeout();

        // Auto-reset if UAC never resolves
        uacTimeoutRef.current = setTimeout(() => {
            if (stateRef.current === 'elevating') {
                console.warn('[CaptureWidget] UAC timeout (45 s) — resetting');
                setState('idle');
            }
        }, UAC_TIMEOUT);

        try {
            const res = await axios.post(`${PROXY_BASE}/api/capture/start`, {}, { timeout: START_TIMEOUT });
            if (res.data.status === 'error') {
                cancelUacTimeout();
                setState('error');
                setErrorMsg(res.data.message || 'Failed to start');
            }
            // else "elevating" — poll will detect when helper is running
        } catch (err: any) {
            cancelUacTimeout();
            const msg = err.response?.data?.message || err.message || 'Failed to reach proxy';
            setState('error');
            setErrorMsg(msg);
        }
    };

    // Shared cleanup: signal the backend, wipe local state
    const resetToIdle = async () => {
        cancelUacTimeout();
        setState('idle');
        setErrorMsg('');
        try {
            await axios.post(`${PROXY_BASE}/api/capture/stop`, {}, { timeout: 5000 });
        } catch {
            // non-critical — backend will clean up on next start attempt anyway
        }
        // Immediately re-poll so local state syncs with server
        fetchStatus();
    };

    const handleCancel = () => resetToIdle();
    const handleDismissError = () => resetToIdle();

    const handleStop = async () => {
        cancelUacTimeout();
        setState('idle');
        try {
            await axios.post(`${PROXY_BASE}/api/capture/stop`, {}, { timeout: 5000 });
        } catch {
            // non-critical
        }
        fetchStatus();
    };

    // ── Render ─────────────────────────────────────────────────────────────────

    // Proxy offline
    if (captureState === 'offline') {
        return (
            <div className="flex items-center gap-2 px-3 py-2 bg-gray-100 border-2 border-gray-400">
                <WifiOff className="w-3.5 h-3.5 text-gray-500 flex-shrink-0" />
                <span className="font-mono text-xs text-gray-600">Proxy offline</span>
            </div>
        );
    }

    // Running
    if (captureState === 'running') {
        return (
            <div className="flex items-center gap-2 px-3 py-2 bg-emerald-50 border-2 border-emerald-700">
                <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse flex-shrink-0" />
                <span className="font-mono text-xs font-bold text-emerald-800">LIVE CAPTURE</span>
                {status.flows !== undefined && (
                    <span className="text-[10px] text-emerald-700 font-mono">
                        {status.flows} flows&nbsp;·&nbsp;{status.rate_fps ?? 0}/s
                    </span>
                )}
                <button
                    onClick={handleStop}
                    title="Stop capture"
                    className="ml-1 p-1 rounded hover:bg-emerald-200 transition-colors"
                >
                    <Square className="w-3 h-3 text-emerald-900 fill-emerald-900" />
                </button>
            </div>
        );
    }

    // Waiting for UAC
    if (captureState === 'elevating') {
        return (
            <div className="flex items-center gap-2 px-3 py-2 bg-yellow-50 border-2 border-yellow-600">
                <div className="w-3 h-3 border-2 border-yellow-600 border-t-transparent rounded-full animate-spin flex-shrink-0" />
                <div className="min-w-0">
                    <span className="font-mono text-xs font-bold text-yellow-800">Requesting admin…</span>
                    <span className="hidden sm:inline text-[10px] text-yellow-700 ml-1">Accept UAC dialog</span>
                </div>
                <button
                    onClick={handleCancel}
                    title="Cancel"
                    className="ml-1 p-0.5 rounded hover:bg-yellow-200 transition-colors flex-shrink-0"
                >
                    <X className="w-3.5 h-3.5 text-yellow-800" />
                </button>
            </div>
        );
    }

    // Error
    if (captureState === 'error') {
        const isNpcap = errorMsg.toLowerCase().includes('npcap');
        return (
            <div className="flex items-center gap-2 px-3 py-2 bg-red-50 border-2 border-red-600">
                <AlertTriangle className="w-3.5 h-3.5 text-red-700 flex-shrink-0" />
                <div className="min-w-0 flex-1">
                    <span
                        className="font-mono text-[10px] text-red-800 block truncate max-w-[180px]"
                        title={errorMsg}
                    >
                        {isNpcap ? 'Npcap not installed' : (errorMsg.length > 35 ? errorMsg.slice(0, 35) + '…' : errorMsg)}
                    </span>
                    {isNpcap && (
                        <a
                            href="https://npcap.com"
                            target="_blank"
                            rel="noreferrer"
                            className="text-[10px] text-blue-600 underline flex items-center gap-0.5 mt-0.5"
                        >
                            Download Npcap <ExternalLink className="w-2.5 h-2.5" />
                        </a>
                    )}
                </div>
                <button
                    onClick={handleDismissError}
                    className="text-[10px] text-red-700 underline ml-1 whitespace-nowrap hover:text-red-900"
                >
                    Dismiss
                </button>
            </div>
        );
    }

    // Idle (default)
    const npcapMissing = status.npcap_installed === false;
    return (
        <button
            onClick={handleStart}
            title={npcapMissing
                ? 'Npcap not installed — click to learn more'
                : 'Start live Npcap packet capture (requires admin)'}
            className={`
        flex items-center gap-2 px-3 py-2 border-2 font-bold text-xs transition-all duration-150
        ${npcapMissing
                    ? 'border-yellow-600 bg-yellow-50 text-yellow-800 hover:bg-yellow-100'
                    : 'border-gray-400 bg-white text-gray-700 hover:bg-gray-50 hover:border-gray-600'
                }
      `}
        >
            <Radio className="w-3.5 h-3.5 flex-shrink-0" />
            <span className="hidden sm:inline">
                {npcapMissing ? 'Install Npcap' : 'Enable Live Capture'}
            </span>
            <span className="sm:hidden">Live</span>
        </button>
    );
}