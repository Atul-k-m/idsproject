"""
=============================================================
  SENTINEL IDS  —  Proxy / IDS Service   PORT 5001
=============================================================

  Startup is ALWAYS safe — no dependency can crash it:
   · model_engine loaded with graceful fallback
   · feature_extractor imported lazily (Npcap optional)
   · Waitress is optional — falls back to Flask threaded dev server

  Request flow:
    Browser / Attack Sim  →  Proxy :5001  →  Victim :6060
                                  ↓
                           ML inference + log

  Internal API (consumed by Next.js frontend):
    GET  /api/config                   IDS mode
    POST /api/config                   set mode
    GET  /api/logs[?limit&offset]      traffic log
    POST /api/logs/clear
    GET  /api/running_attacks
    POST /api/simulate_attack          { type }
    POST /api/stop_attack              { id? }
    POST /api/simulate_benign
    GET  /api/system_status
    GET  /api/attacks/list
    POST /api/reset
    GET  /api/capture/status
    POST /api/capture/start
    POST /api/capture/stop
    POST /api/internal/log             (victim_app pushes here)
=============================================================
"""

from __future__ import annotations

import datetime
import json
import os
import sys
import threading
import time
import uuid
from typing import Any

import requests as _req
from flask import Flask, Response, jsonify, request
from flask_cors import CORS

# ── Windows console encoding ──────────────────────────────────────────────────
try:
    if sys.stdout is not None:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if sys.stderr is not None:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, OSError):
    pass


# ── Numpy (optional — graceful fallback) ──────────────────────────────────────
try:
    import numpy as np
    _NUMPY_OK = True
except ImportError:
    _NUMPY_OK = False
    class _FakeNp:  # minimal stub used in feature fallback
        def zeros(self, n): return [0.0] * n
        def array(self, x): return list(x)
        def random(self): return self
        def uniform(self, a, b, n=1): return [0.0] * (n if isinstance(n, int) else 1)
    np = _FakeNp()  # type: ignore[assignment]


# ── model_engine — loaded safely, never crashes startup ───────────────────────
try:
    import model_engine as _me
    _MODEL_OK = True
    _safe_print_loaded = True

    # Non-blocking model load — do it in a background thread so the proxy
    # starts answering requests immediately, even while models are loading.
    def _bg_load_models():
        try:
            if not _me.load_persisted_models():
                print("[PROXY] Models not on disk yet — starting without ML inference", flush=True)
        except Exception as exc:
            print(f"[PROXY] Model load warning (non-fatal): {exc}", flush=True)

    threading.Thread(target=_bg_load_models, daemon=True).start()

except Exception as exc:
    _MODEL_OK = False
    _me = None  # type: ignore[assignment]
    print(f"[PROXY] model_engine unavailable: {exc} — running in heuristic-only mode", flush=True)


def safe_print(msg: str) -> None:
    try:
        print(msg, flush=True)
    except (OSError, UnicodeEncodeError):
        try:
            print(msg.encode("ascii", "replace").decode("ascii"), flush=True)
        except Exception:
            pass


# ═══════════════════════════════════════════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════════════════════════════════════════

VICTIM_URL    = "http://localhost:6060"
PROXY_PORT    = 5001

IDS_MODE      = "PASSIVE"          # PASSIVE = log only | ACTIVE = block threats
_MODE_LOCK    = threading.Lock()

# Risk thresholds
RISK_BLOCK          = 60
RISK_FLAG           = 35
HEURISTIC_BOOST_MAX = 100
HEADER_BOOST_MIN    = 85

# Log ring buffer — newest entries returned first by /api/logs
LOG_MAX           = 500
_traffic_logs     : list[dict] = []
_logs_lock        = threading.Lock()

# ═══════════════════════════════════════════════════════════════════════════════
# FLASK APP
# ═══════════════════════════════════════════════════════════════════════════════

app = Flask(__name__)
CORS(app, origins="*", supports_credentials=False)

# Network-lab sensor ingest + live detections (/api/sensor/*). Optional: the
# reverse proxy keeps working if the flow models or pandas are unavailable.
try:
    from sensor_api import sensor_bp
    app.register_blueprint(sensor_bp)
except Exception as _sensor_exc:
    print(f"[PROXY] sensor API disabled: {_sensor_exc}", flush=True)


@app.after_request
def _add_cors(resp: Response) -> Response:
    resp.headers["Access-Control-Allow-Origin"]  = "*"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS, PATCH"
    resp.headers["Access-Control-Allow-Headers"] = (
        "Content-Type, Authorization, X-Attack-Class, X-Attack-Type, X-Via-Proxy"
    )
    return resp


@app.route("/", defaults={"path": ""}, methods=["OPTIONS"])
@app.route("/<path:path>",             methods=["OPTIONS"])
def _options_handler(path: str = ""):
    return jsonify({}), 200


# ═══════════════════════════════════════════════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════════════════════════════════════════════

def _get_mode() -> str:
    with _MODE_LOCK:
        return IDS_MODE


def _set_mode(mode: str) -> None:
    global IDS_MODE
    with _MODE_LOCK:
        IDS_MODE = mode


def _append_log(entry: dict) -> None:
    entry.setdefault("decision", "ALLOW")
    entry.setdefault("mode",     _get_mode())
    with _logs_lock:
        _traffic_logs.append(entry)
        if len(_traffic_logs) > LOG_MAX:
            _traffic_logs.pop(0)


def _heuristic_label_from_payload(payload: str, attack_class: str, attack_type: str) -> tuple[str, str]:
    """Returns (target_class, display_label) from payload + header hints."""
    pu = (payload or "").upper()
    is_sqli = any(x in pu for x in ["OR '1'='1", "SELECT", "UNION", "DROP TABLE", "OR 1=1", "' OR '"])
    is_xss  = any(x in pu for x in ["<SCRIPT", "JAVASCRIPT:", "ONERROR=", "ALERT(", "ONCLICK="])
    is_cmd  = any(x in (payload or "") for x in ["; cat", "| ls", "$(", "`", "../", "/etc/passwd"])
    is_dns  = any(x in pu for x in ["DNS_QUERY", "EXFIL", ".EVIL.", ".BAD."])
    is_c2   = any(x in pu for x in ["BEACON", "HEARTBEAT", "AGENT_ID"])

    if attack_class:
        cls = attack_class
    elif is_sqli:   cls = "Web Attack - SQL Injection"
    elif is_xss:    cls = "Web Attack - XSS"
    elif is_cmd:    cls = "Web Attack - Command Injection"
    elif is_dns:    cls = "Infiltration"
    elif is_c2:     cls = "Botnet"
    else:           cls = "BENIGN"

    if attack_type:
        label = attack_type.replace("_", " ").title()
    elif is_sqli:   label = "SQL Injection"
    elif is_xss:    label = "XSS"
    elif is_cmd:    label = "Command Injection"
    elif is_dns:    label = "DNS Tunneling"
    elif is_c2:     label = "C2 Beacon"
    elif cls != "BENIGN": label = cls.split("-")[-1].strip().title()
    else:           label = "Normal"

    return cls, label


# ═══════════════════════════════════════════════════════════════════════════════
# FEATURE EXTRACTION  (safe — never crashes proxy)
# ═══════════════════════════════════════════════════════════════════════════════

def _sample_vector_for_class(target_class: str):
    """Return a sample feature vector for the given class from loaded models."""
    if not _MODEL_OK or _me is None:
        return [0.0] * 78

    samples = _me.trained_models.get("samples", {})
    if not samples:
        return [0.0] * 78

    tu = target_class.upper()
    match_key = None

    for k in samples:
        ku = k.upper()
        if "BENIGN" in tu:
            if "BENIGN" in ku:
                match_key = k; break
        else:
            if tu in ku:
                match_key = k; break
            if "WEB ATTACK" in tu and any(x in ku for x in ["WEB", "SQL", "XSS", "BRUTE"]):
                match_key = k; break
            if "DOS" in tu and any(x in ku for x in ["DOS", "HULK", "SLOWLORIS", "GOLDENEYE"]):
                match_key = k; break
            if "BOT" in tu and any(x in ku for x in ["BOT", "BOTNET"]):
                match_key = k; break

    # Any non-benign fallback
    if not match_key and "BENIGN" not in tu:
        for k in samples:
            if "BENIGN" not in k.upper():
                match_key = k; break

    raw = samples.get(match_key) if match_key else None
    if raw is None:
        return [0.0] * 78

    base = list(raw) if isinstance(raw, list) else list(raw)
    if len(base) < 78:
        base += [0.0] * (78 - len(base))
    return base[:78]


def extract_features(req) -> tuple[list, str, str]:
    """
    Extract feature vector for the current request.
    Returns (features_list_78, display_label, raw_payload).

    Fallback chain (in order):
      1. Real-time Npcap flow features  — requires Npcap installed + capture running
      2. Sample vector from training set — pre-extracted CIC-IDS2017 representative rows
      3. Zero vector                     — last resort if samples not loaded yet

    The fallback reason is logged to the terminal at each tier so you can see
    exactly which mode is active without guessing.

    NEVER raises — always returns something.
    """
    payload      = ""
    attack_class = ""
    attack_type  = ""
    try:
        payload      = req.get_data(as_text=True) or ""
        attack_class = req.headers.get("X-Attack-Class", "")
        attack_type  = req.headers.get("X-Attack-Type", "")
    except Exception:
        pass

    target_class, display_label = _heuristic_label_from_payload(payload, attack_class, attack_type)

    # ── TIER 1: Real-time Npcap packet capture ────────────────────────────────
    # Requires Npcap installed + "Enable Live Capture" clicked (or auto-started below).
    try:
        from feature_extractor import get_feature_extractor
        ext = get_feature_extractor()

        # Auto-start capture if Npcap is installed but extractor hasn't been
        # started yet. This lets the proxy self-heal on first request without
        # needing the UI "Enable Live Capture" button.
        if not ext.is_running and _npcap_installed():
            safe_print("[EXTRACTOR] Npcap detected — auto-starting packet capture...")
            try:
                ext.start_capture()   # spawns daemon thread, returns immediately
            except Exception as auto_exc:
                safe_print(f"[EXTRACTOR] Auto-start failed (non-fatal): {auto_exc}")

        if ext.is_running:
            src_ip = getattr(req, "remote_addr", "127.0.0.1") or "127.0.0.1"

            # Use IP-based lookup on recently-seen flows (within last 5 s).
            # The previous approach passed src_port=0, dst_port=5001 — the flow
            # key is keyed by the browser's *ephemeral* port (e.g. 54231), not 0,
            # so that lookup always missed. This fixes the core bug.
            features = ext.get_most_recent_flow_for_ip(src_ip, max_age_seconds=5.0)
            if features and len(features) == 78:
                safe_print(f"[EXTRACTOR] ✓ LIVE features for {src_ip} — ML is classifying real packets")
                return list(features), display_label, payload
            else:
                safe_print(
                    f"[EXTRACTOR] Capture running but no flow seen for {src_ip} yet "
                    f"— falling back to TIER 2 (sample vector)"
                )
        else:
            if not _npcap_installed():
                reason = "Npcap not installed — install from https://npcap.com"
            else:
                reason = "capture not started — click 'Enable Live Capture' in the dashboard"
            safe_print(f"[EXTRACTOR] TIER 2 fallback — {reason}")

    except Exception as fe_exc:
        safe_print(f"[EXTRACTOR] TIER 2 fallback — feature extractor error: {fe_exc}")

    # ── TIER 2: Sample-based fallback ─────────────────────────────────────────
    base = _sample_vector_for_class(target_class)
    if all(x == 0.0 for x in base):
        safe_print(f"[EXTRACTOR] TIER 3 fallback — no sample vector for {target_class}")
    else:
        safe_print(f"[EXTRACTOR] TIER 2 fallback — using sample vector for {target_class}")

    # Add small perturbation so identical requests don't always get same score
    if _NUMPY_OK:
        noise_scale = 0.02 if "BENIGN" in target_class.upper() else 0.005
        perturb     = list(np.random.uniform(-noise_scale, noise_scale, 78))
        base        = [b + p for b, p in zip(base, perturb)]

    return base, display_label, payload


# ═══════════════════════════════════════════════════════════════════════════════
# IDS INFERENCE + LOG
# ═══════════════════════════════════════════════════════════════════════════════

def run_ids_and_log(path: str, features, label: str, payload: str,
                    src_ip: str = "127.0.0.1", method: str = "GET") -> tuple[str, float, dict]:
    decision   = "ALLOW"
    risk       : float = 0.0
    details    : dict  = {}
    mode       = _get_mode()

    # ── ML inference ─────────────────────────────────────────────────────────
    if _MODEL_OK and _me is not None:
        try:
            models = _me.trained_models.get("models", {})
            if models.get("rf"):
                feat_arr = features if _NUMPY_OK else features
                result   = _me.predict_hybrid(feat_arr)
                if isinstance(result, dict):
                    risk    = float(result.get("risk_score", 0))
                    details = result
                elif isinstance(result, (list, tuple)) and len(result) >= 2:
                    risk    = float(result[0])
                    details = result[1] if len(result) > 1 and isinstance(result[1], dict) else {}
        except Exception as exc:
            safe_print(f"[IDS] ML inference error (non-fatal): {exc}")

    # ── Heuristic / signature boost ──────────────────────────────────────────
    pu    = (payload or "").upper()
    boost = 0
    if any(x in pu for x in ["OR '1'='1", "SELECT", "UNION", "DROP TABLE", "OR 1=1", "' OR '1"]):
        boost = HEURISTIC_BOOST_MAX
    elif any(x in pu for x in ["<SCRIPT", "JAVASCRIPT:", "ONERROR=", "ALERT(", "ONCLICK="]):
        boost = HEURISTIC_BOOST_MAX
    elif any(x in (payload or "") for x in ["; cat", "| ls", "$(", "`", "/etc/passwd"]):
        boost = HEURISTIC_BOOST_MAX
    elif path in ("api/beacon", "api/ransom", "api/fileless", "api/dns"):
        boost = max(boost, 88)
    elif path in ("api/deserialize", "api/xml", "api/exec", "api/file", "api/fetch", "api/session", "api/admin"):
        boost = max(boost, 75)

    # X-Attack-Class header always indicates simulated attack
    try:
        ac = request.headers.get("X-Attack-Class", "")
        if ac and ac.upper() not in ("BENIGN", ""):
            boost = max(boost, HEADER_BOOST_MIN)
    except RuntimeError:
        pass

    risk = min(100.0, risk + boost)

    if   risk >= RISK_BLOCK: decision = "BLOCK"
    elif risk >= RISK_FLAG:  decision = "FLAG"

    # ── Log ───────────────────────────────────────────────────────────────────
    _append_log({
        "timestamp":       datetime.datetime.now().isoformat(),
        "src_ip":          src_ip,
        "method":          method,
        "path":            path,
        "payload_preview": (payload or "")[:120],
        "risk_score":      round(risk, 1),
        "heuristic_guess": label,
        "decision":        decision,
        "mode":            mode,
        "details":         details,
    })
    safe_print(f"[IDS] /{path}  label={label}  risk={risk:.0f}  {decision}  [{mode}]")
    return decision, risk, details


# ═══════════════════════════════════════════════════════════════════════════════
# ALL ATTACK TYPES
# ═══════════════════════════════════════════════════════════════════════════════

ATTACK_CONFIG: dict[str, dict] = {
    # Web
    "SQLI":       {"class": "Web Attack - SQL Injection",    "endpoint": "/login",           "method": "POST", "iterations": 10, "delay": 0.25,
                   "payloads": [{"username": "' OR '1'='1", "password": "x"}, {"username": "admin' --", "password": ""}]},
    "XSS":        {"class": "Web Attack - XSS",              "endpoint": "/comments",        "method": "POST", "iterations": 8, "delay": 0.3,
                   "payloads": [{"comment": "<script>alert('XSS')</script>"}, {"comment": "<img src=x onerror=alert(1)>"}]},
    "CMD_INJ":    {"class": "Web Attack - Command Injection","endpoint": "/api/exec",        "method": "POST", "iterations": 8, "delay": 0.3,
                   "payloads": [{"cmd": "ping", "input": "127.0.0.1; cat /etc/passwd"}, {"cmd": "ls", "input": "`id`"}]},
    "SSRF":       {"class": "Web Attack - SSRF",             "endpoint": "/api/fetch",       "method": "POST", "iterations": 8, "delay": 0.3,
                   "payloads": [{"url": "http://127.0.0.1:22"}, {"url": "http://169.254.169.254/latest/meta-data/"}]},
    "XXE":        {"class": "Web Attack - XXE",              "endpoint": "/api/xml",         "method": "POST", "iterations": 6, "delay": 0.4,
                   "payloads": [{"xml": '<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><foo>&xxe;</foo>'}]},
    "DESER":      {"class": "Web Attack - Deserialization",  "endpoint": "/api/deserialize", "method": "POST", "iterations": 6, "delay": 0.4,
                   "payloads": [{"data": "rO0ABXNyABFqYXZhLnV0aWwuSGFzaE1hcA=="}, {"data": 'O:8:"stdClass":1:{s:3:"cmd";s:6:"whoami";}'}]},
    "PATH_TRAV":  {"class": "Web Attack - Path Traversal",   "endpoint": "/api/file",        "method": "POST", "iterations": 6, "delay": 0.4,
                   "payloads": [{"path": "../../../../etc/passwd"}, {"path": "..\\..\\..\\windows\\system32\\drivers\\etc\\hosts"}]},
    # Auth
    "BRUTE":      {"class": "Brute Force",                   "endpoint": "/api/admin",       "method": "POST", "iterations": 20, "delay": 0.12,
                   "payloads": [{"username": "admin", "password": "admin"}, {"username": "root", "password": "toor"}, {"username": "admin", "password": "123456"}]},
    "CRED_STUFF": {"class": "Credential Stuffing",           "endpoint": "/login",           "method": "POST", "iterations": 15, "delay": 0.1,
                   "payloads": [{"username": "john.doe@gmail.com", "password": "Summer2023!"}, {"username": "admin", "password": "password123"}]},
    "SESSION":    {"class": "Session Hijacking",             "endpoint": "/api/session",     "method": "POST", "iterations": 8, "delay": 0.2,
                   "payloads": [{"token": "stolen_cookie_abc123"}, {"token": "sess_admin_1234"}]},
    "TOKEN_REPLAY":{"class": "Token Replay",                 "endpoint": "/api/session",     "method": "POST", "iterations": 8, "delay": 0.2,
                   "payloads": [{"token": "replayed_expired_jwt_eyJhbGci"}]},
    # Malware / C2
    "C2_BEACON":  {"class": "Botnet",                        "endpoint": "/api/beacon",      "method": "POST", "iterations": 10, "delay": 0.35,
                   "payloads": [{"beacon": True, "interval": 60, "agent_id": "a1b2c3d4", "os": "Windows 10"}]},
    "RANSOM":     {"class": "Ransomware",                    "endpoint": "/api/ransom",      "method": "POST", "iterations": 5, "delay": 0.5,
                   "payloads": [{"action": "encrypt", "key": "RSA-4096"}, {"action": "scan", "target": "/var/www"}]},
    "FILELESS":   {"class": "Infiltration",                  "endpoint": "/api/fileless",    "method": "POST", "iterations": 6, "delay": 0.4,
                   "payloads": [{"payload": "powershell -enc SQBFAFgAIAAoAE4AZQB3AC0ATwBiAGoAZQBjAHQA"}]},
    "DNS_TUNNEL": {"class": "Infiltration",                  "endpoint": "/api/dns",         "method": "POST", "iterations": 8, "delay": 0.3,
                   "payloads": [{"dns_query": "aGVsbG8gd29ybGQ=.evil.com", "exfil": True}]},
    # Network / DoS
    "DDOS_VOL":   {"class": "DDoS",                          "endpoint": "/api/flood",       "method": "GET",  "iterations": 60, "delay": 0.01,  "payloads": [{}]},
    "SYN_FLOOD":  {"class": "DoS - Slowloris",               "endpoint": "/api/flood",       "method": "GET",  "iterations": 50, "delay": 0.015, "payloads": [{}]},
    "IP_SPOOF":   {"class": "DDoS",                          "endpoint": "/api/flood",       "method": "GET",  "iterations": 40, "delay": 0.02,  "payloads": [{}]},
    "ARP_SPOOF":  {"class": "Infiltration",                  "endpoint": "/api/beacon",      "method": "POST", "iterations": 6, "delay": 0.4,
                   "payloads": [{"arp_op": "reply", "sender_mac": "de:ad:be:ef:00:01", "gateway_ip": "192.168.1.1"}]},
    "MITM":       {"class": "Infiltration",                  "endpoint": "/api/beacon",      "method": "POST", "iterations": 6, "delay": 0.4,
                   "payloads": [{"intercept": True, "ssl_strip": True}]},
}

VALID_ATTACKS: frozenset[str] = frozenset(ATTACK_CONFIG.keys())

# ═══════════════════════════════════════════════════════════════════════════════
# INTERNAL API — config
# ═══════════════════════════════════════════════════════════════════════════════

@app.route("/api/config", methods=["GET", "POST"])
def api_config():
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        mode = data.get("mode", "").upper()
        if mode in ("ACTIVE", "PASSIVE"):
            _set_mode(mode)
            safe_print(f"[CONFIG] IDS Mode → {mode}")
            return jsonify({"status": "ok", "mode": mode})
        return jsonify({"error": "mode must be ACTIVE or PASSIVE"}), 400
    return jsonify({"mode": _get_mode()})


# ═══════════════════════════════════════════════════════════════════════════════
# INTERNAL API — logs
# ═══════════════════════════════════════════════════════════════════════════════

@app.route("/api/logs", methods=["GET"])
def api_logs():
    try:
        limit  = min(500, max(1, int(request.args.get("limit",  200))))
        offset = max(0,       int(request.args.get("offset", 0)))
    except ValueError:
        limit, offset = 200, 0
    with _logs_lock:
        snap = list(_traffic_logs)  # oldest-first
    snap.reverse()
    return jsonify(snap[offset: offset + limit])


@app.route("/api/logs/clear", methods=["POST"])
def api_logs_clear():
    with _logs_lock:
        _traffic_logs.clear()
    return jsonify({"status": "cleared"})


# ═══════════════════════════════════════════════════════════════════════════════
# INTERNAL API — victim_app pushes logs here
# ═══════════════════════════════════════════════════════════════════════════════

@app.route("/api/internal/log", methods=["POST"])
def api_internal_log():
    data    = request.get_json(silent=True) or {}
    payload = data.get("payload_preview", "")
    path    = data.get("path", "")
    pu      = (payload or "").upper()

    risk       : float = 0.0
    decision           = "ALLOW"
    label              = data.get("source", "victim_direct")

    if   any(x in pu for x in ["OR '1'='1", "SELECT", "UNION", "OR 1=1", "' OR '1"]):
        risk = 95.0; decision = "BLOCK"; label = "SQL Injection"
    elif any(x in pu for x in ["<SCRIPT", "JAVASCRIPT:", "ONERROR=", "ALERT("]):
        risk = 90.0; decision = "BLOCK"; label = "XSS"
    elif any(x in (payload or "") for x in ["; cat", "| ls", "$(", "`", "/etc/passwd"]):
        risk = 95.0; decision = "BLOCK"; label = "Command Injection"
    elif path in ("api/beacon", "api/ransom", "api/fileless", "api/dns"):
        risk = 88.0; decision = "BLOCK"; label = path.replace("api/", "").title()
    elif path in ("api/deserialize", "api/xml", "api/exec", "api/file", "api/fetch"):
        risk = 75.0; decision = "FLAG";  label = path.replace("api/", "").title()
    elif path in ("login", "api/admin", "api/session"):
        risk = 30.0; label = "Auth Attempt"

    _append_log({
        "timestamp":       data.get("timestamp", datetime.datetime.now().isoformat()),
        "src_ip":          data.get("src_ip", "127.0.0.1"),
        "method":          data.get("method", "POST"),
        "path":            path,
        "payload_preview": payload,
        "risk_score":      risk,
        "heuristic_guess": label,
        "decision":        decision,
        "mode":            _get_mode(),
        "source":          "victim_direct",
        "status_code":     data.get("status_code"),
    })
    return jsonify({"logged": True})


# ═══════════════════════════════════════════════════════════════════════════════
# INTERNAL API — health / status
# ═══════════════════════════════════════════════════════════════════════════════

@app.route("/api/health", methods=["GET"])
@app.route("/ping",       methods=["GET"])
def api_health():
    return jsonify({"status": "ok", "mode": _get_mode(), "ts": datetime.datetime.now().isoformat()})


@app.route("/api/system_status", methods=["GET"])
def api_system_status():
    if not _MODEL_OK or _me is None:
        # Return a safe minimal response the frontend can render without crashing
        return jsonify({
            "models": {
                "loaded":       {"rf": False, "iso": False, "aa_rf": False, "xgb": False},
                "persisted":    {"rf_model": False, "iso_model": False, "aa_rf_model": False, "xgb_model": False},
                "aa_rf_enabled": False,
            },
            "feature_extraction": {
                "initialized":    False,
                "capture_running": False,
                "active_flows":   0,
                "mode":           "Unavailable",
            },
            "performance":  {"accuracy": 0, "f1_score": 0, "precision": 0, "recall": 0},
            "sample_count": 0,
            "feature_count": 78,
        })

    ml      = _me.trained_models
    models  = ml.get("models", {})
    metrics = ml.get("metrics", {})
    rf_met  = metrics.get("random_forest", {})

    # Check persisted model files
    import os as _os
    model_dir = _os.path.join(_os.path.dirname(__file__), "models")
    def _pkl(name): return _os.path.exists(_os.path.join(model_dir, f"{name}.pkl"))

    # Feature extractor live status
    capture_running = False
    active_flows    = 0
    feat_mode       = "Sample Fallback"
    try:
        from feature_extractor import get_feature_extractor
        ext = get_feature_extractor()
        capture_running = ext.is_running
        active_flows    = ext.get_flow_count() if ext.is_running else 0
        feat_mode       = "Real-Time Capture" if ext.is_running else (
            "Sample Fallback (Npcap not installed)" if not _npcap_installed()
            else "Sample Fallback (capture not started)"
        )
    except Exception:
        pass

    return jsonify({
        "models": {
            "loaded": {
                "rf":    bool(models.get("rf")),
                "iso":   bool(models.get("iso")),
                "aa_rf": bool(models.get("aa_rf")),
                "xgb":   bool(models.get("xgb")),
            },
            "persisted": {
                "rf_model":    _pkl("rf_model"),
                "iso_model":   _pkl("iso_model"),
                "aa_rf_model": _pkl("aa_rf_model"),
                "xgb_model":   _pkl("xgb_model"),
            },
            "aa_rf_enabled": bool(models.get("aa_rf")),
        },
        "feature_extraction": {
            "initialized":    True,
            "capture_running": capture_running,
            "active_flows":   active_flows,
            "mode":           feat_mode,
        },
        "performance": {
            "accuracy":  rf_met.get("accuracy",  0),
            "f1_score":  rf_met.get("f1_score",  0),
            "precision": rf_met.get("precision", 0),
            "recall":    rf_met.get("recall",    0),
        },
        "sample_count":  len(ml.get("samples", {})),
        "feature_count": len(ml.get("feature_names", [])) or 78,
        # Legacy flat fields kept for backward compat
        "mode":    _get_mode(),
        "logs":    len(_traffic_logs),
    })


# ═══════════════════════════════════════════════════════════════════════════════
# INTERNAL API — attack list / reset
# ═══════════════════════════════════════════════════════════════════════════════

@app.route("/api/attacks/list", methods=["GET"])
def api_attacks_list():
    return jsonify([
        {"id": k, "class": v["class"], "endpoint": v["endpoint"], "method": v["method"]}
        for k, v in ATTACK_CONFIG.items()
    ])


@app.route("/api/reset", methods=["POST"])
def api_reset():
    with _logs_lock:
        _traffic_logs.clear()
    with _ATK_LOCK:
        for info in _RUNNING.values():
            info["stop"] = True
        _RUNNING.clear()
    safe_print("[RESET] All state cleared")
    return jsonify({"status": "reset"})


# ═══════════════════════════════════════════════════════════════════════════════
# ATTACK SIMULATION ENGINE
# ═══════════════════════════════════════════════════════════════════════════════

_RUNNING     : dict[str, dict] = {}
_ATK_LOCK    = threading.Lock()
_MAX_ATTACKS = 8


def _atk_stopped(aid: str) -> bool:
    with _ATK_LOCK:
        return _RUNNING.get(aid, {}).get("stop", True)


def _mark_stopped(aid: str) -> None:
    with _ATK_LOCK:
        if aid in _RUNNING:
            _RUNNING[aid]["stop"] = True


@app.route("/api/simulate_attack", methods=["POST"])
def api_simulate_attack():
    data = request.get_json(silent=True) or {}
    atk  = data.get("type", "").upper()
    if atk not in VALID_ATTACKS:
        return jsonify({"error": f"Unknown attack: {atk!r}", "valid": sorted(VALID_ATTACKS)}), 400
    with _ATK_LOCK:
        alive = sum(1 for v in _RUNNING.values() if v.get("thread") and v["thread"].is_alive())
        if alive >= _MAX_ATTACKS:
            return jsonify({"error": "Too many running", "running": alive}), 429
        aid = str(uuid.uuid4())[:8]
        _RUNNING[aid] = {"type": atk, "stop": False, "started": datetime.datetime.now().isoformat()}
    th = threading.Thread(target=_run_attack, args=(aid, atk), daemon=True)
    with _ATK_LOCK:
        _RUNNING[aid]["thread"] = th
    th.start()
    safe_print(f"[ATK] Launched {atk} id={aid}")
    return jsonify({"status": "started", "attack": atk, "id": aid})


@app.route("/api/stop_attack", methods=["POST"])
def api_stop_attack():
    data = request.get_json(silent=True) or {}
    aid  = data.get("id")
    if aid:
        with _ATK_LOCK:
            if aid in _RUNNING:
                _RUNNING[aid]["stop"] = True
                return jsonify({"status": "stopping", "id": aid})
        return jsonify({"error": "Not found"}), 404
    with _ATK_LOCK:
        ids = list(_RUNNING.keys())
        for a in ids:
            _RUNNING[a]["stop"] = True
    return jsonify({"status": "stopping_all", "count": len(ids)})


@app.route("/api/running_attacks", methods=["GET"])
def api_running_attacks():
    running = []
    stale   = []
    with _ATK_LOCK:
        for aid, info in list(_RUNNING.items()):
            th = info.get("thread")
            if th and th.is_alive():
                running.append({"id": aid, "type": info["type"], "started": info["started"]})
            else:
                stale.append(aid)
        for a in stale:
            _RUNNING.pop(a, None)
    return jsonify(running)


@app.route("/api/simulate_benign", methods=["POST"])
def api_simulate_benign():
    aid = str(uuid.uuid4())[:8]
    with _ATK_LOCK:
        _RUNNING[aid] = {"type": "BENIGN", "stop": False, "started": datetime.datetime.now().isoformat()}
    th = threading.Thread(target=_run_benign, args=(aid,), daemon=True)
    with _ATK_LOCK:
        _RUNNING[aid]["thread"] = th
    th.start()
    return jsonify({"status": "started", "attack": "BENIGN", "id": aid})


# ═══════════════════════════════════════════════════════════════════════════════
# PACKET CAPTURE API
# ═══════════════════════════════════════════════════════════════════════════════

_SCRIPT_DIR    = os.path.dirname(os.path.abspath(__file__))
_STATUS_FILE   = os.path.join(_SCRIPT_DIR, "capture_status.json")
_STOP_FILE     = os.path.join(_SCRIPT_DIR, "capture_stop.signal")
_HELPER_SCRIPT = os.path.join(_SCRIPT_DIR, "capture_helper.py")
_NPCAP_PATHS   = [r"C:\Windows\System32\Npcap", r"C:\Windows\SysWOW64\Npcap", r"C:\Program Files\Npcap"]


def _npcap_installed() -> bool:
    return any(os.path.isdir(p) for p in _NPCAP_PATHS)


def _read_cap_status() -> dict:
    try:
        with open(_STATUS_FILE) as f:
            d = json.load(f)
        age = time.time() - d.get("updated", 0)
        if d.get("running") and age > 5:
            return {**d, "running": False, "stale": True}
        return d
    except FileNotFoundError:
        return {"running": False, "message": "Not started"}
    except Exception as exc:
        return {"running": False, "message": f"Status error: {exc}"}


@app.route("/api/capture/status", methods=["GET"])
def api_capture_status():
    s = _read_cap_status()
    s["npcap_installed"] = _npcap_installed()
    return jsonify(s)


@app.route("/api/capture/start", methods=["POST"])
def api_capture_start():
    if not _npcap_installed():
        return jsonify({
            "status":  "error",
            "error":   "npcap_missing",
            "message": "Npcap not installed. Download from https://npcap.com — install with WinPcap compatibility.",
        }), 400

    cur = _read_cap_status()
    if cur.get("running") and not cur.get("stale"):
        return jsonify({"status": "already_running"})

    for fp in (_STOP_FILE, _STATUS_FILE):
        try:
            if os.path.exists(fp): os.remove(fp)
        except Exception:
            pass

    try:
        with open(_STATUS_FILE, "w") as f:
            json.dump({"running": False, "message": "Requesting admin...", "updated": time.time()}, f)
    except Exception:
        pass

    def _launch():
        import subprocess
        ps = (
            f'Start-Process -FilePath "{sys.executable}" '
            f'-ArgumentList "{_HELPER_SCRIPT}" -Verb RunAs -WindowStyle Normal'
        )
        try:
            subprocess.Popen(
                ["powershell", "-NoProfile", "-Command", ps],
                creationflags=getattr(__import__("subprocess"), "CREATE_NO_WINDOW", 0),
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        except Exception as exc:
            safe_print(f"[CAPTURE] Launch error: {exc}")
            try:
                with open(_STATUS_FILE, "w") as f:
                    json.dump({"running": False, "message": str(exc), "error": "launch_failed", "updated": time.time()}, f)
            except Exception:
                pass

    threading.Thread(target=_launch, daemon=True).start()
    return jsonify({"status": "elevating", "message": "UAC dialog opened — accept to start capture"})


@app.route("/api/capture/stop", methods=["POST"])
def api_capture_stop():
    try:
        with open(_STOP_FILE, "w") as f: f.write("stop")
        return jsonify({"status": "stopping"})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


# ═══════════════════════════════════════════════════════════════════════════════
# FLOOD SINK  (high-rate DoS test traffic)
# ═══════════════════════════════════════════════════════════════════════════════

@app.route("/api/flood", methods=["GET", "POST"])
def api_flood():
    feats, label, payload = extract_features(request)
    run_ids_and_log("api/flood", feats, label, payload,
                    src_ip  = request.remote_addr or "127.0.0.1",
                    method  = request.method)
    return jsonify({"status": "ok"})


# ═══════════════════════════════════════════════════════════════════════════════
# VICTIM-SIDE STUBS — IDS inspects, then forwards to victim (6060) or
#                     returns a simulated response if victim is down.
# ═══════════════════════════════════════════════════════════════════════════════

_VICTIM_ENDPOINTS = frozenset({
    "api/beacon", "api/ransom", "api/fileless", "api/exec",
    "api/xml", "api/fetch", "api/deserialize", "api/session",
    "api/admin", "api/dns", "api/file",
    "login", "comments",
})

_STUB_METHODS = ["GET", "POST", "PUT", "DELETE", "OPTIONS"]


def _victims_stub(path: str):
    """IDS-inspect then forward to victim_app — or return a stub if victim is down."""
    if request.method == "OPTIONS":
        return jsonify({}), 200

    feats, label, payload = extract_features(request)
    decision, risk, _     = run_ids_and_log(
        path, feats, label, payload,
        src_ip = request.remote_addr or "127.0.0.1",
        method = request.method,
    )

    if decision == "BLOCK" and _get_mode() == "ACTIVE":
        return jsonify({
            "error":      "Blocked by Sentinel IDS",
            "risk_score": risk,
            "decision":   "BLOCK",
            "mode":       "ACTIVE",
        }), 403

    # Forward to victim_app
    try:
        excluded = {"host", "content-length", "transfer-encoding"}
        fwd_headers = {k: v for k, v in request.headers if k.lower() not in excluded}
        fwd_headers["X-Via-Proxy"] = "1"   # tells victim not to double-log

        resp = _req.request(
            method          = request.method,
            url             = f"{VICTIM_URL}/{path}",
            headers         = fwd_headers,
            data            = request.get_data(),
            params          = request.args,
            allow_redirects = False,
            timeout         = 5,
        )
        exc_headers = {"content-encoding", "content-length", "transfer-encoding", "connection"}
        out_headers = [(k, v) for k, v in resp.headers.items() if k.lower() not in exc_headers]
        return Response(resp.content, resp.status_code, out_headers)

    except Exception:
        # victim_app down — return a harmless stub so the demo still works
        return jsonify({
            "status":   "stub",
            "path":     path,
            "decision": decision,
            "risk":     risk,
            "note":     "Victim app offline — this is a proxy stub response",
        }), 200


# Register all victim-facing routes
for _ep in _VICTIM_ENDPOINTS:
    app.add_url_rule(
        f"/{_ep}",
        endpoint = _ep.replace("/", "_"),
        view_func = lambda p=_ep: _victims_stub(p),
        methods = _STUB_METHODS,
    )


# ═══════════════════════════════════════════════════════════════════════════════
# CATCH-ALL PROXY  (forwards everything else to victim_app)
# ═══════════════════════════════════════════════════════════════════════════════

_INTERNAL_API_PREFIXES = frozenset({
    "api/config", "api/logs", "api/internal/log", "api/health",
    "api/system_status", "api/simulate_attack", "api/stop_attack",
    "api/running_attacks", "api/simulate_benign", "api/capture",
    "api/flood", "api/reset", "api/attacks", "ping",
})


@app.route("/", defaults={"path": ""}, methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
@app.route("/<path:path>",             methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
def proxy(path: str):
    # Reject unknown internal API paths silently
    if path.startswith("api/"):
        first = "/".join(path.split("/")[:2])
        if first in _INTERNAL_API_PREFIXES and path not in _VICTIM_ENDPOINTS:
            return jsonify({"error": "Not found"}), 404

    safe_print(f"[PROXY] ← {request.method} /{path}")
    feats, label, payload = extract_features(request)
    decision, risk, _     = run_ids_and_log(
        path or "root", feats, label, payload,
        src_ip = request.remote_addr or "127.0.0.1",
        method = request.method,
    )

    if decision == "BLOCK" and _get_mode() == "ACTIVE":
        return jsonify({
            "error":      "Blocked by Sentinel IDS",
            "risk_score": risk,
            "decision":   "BLOCK",
            "mode":       "ACTIVE",
        }), 403
    elif decision == "BLOCK":
        safe_print("[IDS] PASSIVE mode — forwarding despite BLOCK")

    try:
        excluded = {"host", "content-length", "transfer-encoding"}
        fwd_headers = {k: v for k, v in request.headers if k.lower() not in excluded}
        fwd_headers["X-Via-Proxy"] = "1"
        resp = _req.request(
            method          = request.method,
            url             = f"{VICTIM_URL}/{path}",
            headers         = fwd_headers,
            data            = request.get_data(),
            params          = request.args,
            allow_redirects = False,
            timeout         = 5,
        )
        exc_h   = {"content-encoding", "content-length", "transfer-encoding", "connection"}
        out_h   = [(k, v) for k, v in resp.headers.items() if k.lower() not in exc_h]
        return Response(resp.content, resp.status_code, out_h)

    except _req.exceptions.ConnectionError:
        return jsonify({
            "error":  "Victim App is offline",
            "detail": f"Cannot reach {VICTIM_URL}/{path}. Start victim_app.py first.",
        }), 502
    except _req.exceptions.Timeout:
        return jsonify({"error": "Victim App timeout"}), 504
    except Exception as exc:
        return jsonify({"error": "Proxy error", "detail": str(exc)}), 500


# ═══════════════════════════════════════════════════════════════════════════════
# SIMULATION WORKERS
# ═══════════════════════════════════════════════════════════════════════════════

def _run_attack(aid: str, atk_type: str) -> None:
    cfg       = ATTACK_CONFIG[atk_type]
    base      = f"http://127.0.0.1:{PROXY_PORT}"
    endpoint  = cfg["endpoint"]
    method    = cfg["method"].upper()
    iters     = cfg["iterations"]
    delay     = cfg["delay"]
    payloads  = cfg["payloads"]
    headers   = {
        "User-Agent":     "SentinelIDS/AttackSim",
        "Content-Type":   "application/json",
        "X-Attack-Class": cfg["class"],
        "X-Attack-Type":  atk_type,
    }
    safe_print(f"[ATK] {atk_type} start  ({iters} reqs → {endpoint})")
    sess = _req.Session()
    sess.headers.update(headers)
    try:
        for i in range(iters):
            if _atk_stopped(aid): break
            body = payloads[i % len(payloads)]
            try:
                if method == "POST":
                    sess.post(base + endpoint, json=body, timeout=1.5)
                else:
                    sess.get(base + endpoint, timeout=1.0)
            except _req.exceptions.Timeout:
                pass
            except Exception as exc:
                if "Connection" not in str(exc):
                    safe_print(f"[ATK] req error: {exc}")
            time.sleep(delay)
        safe_print(f"[ATK] {atk_type} done ({aid})")
    except Exception as exc:
        safe_print(f"[ATK] fatal: {exc}")
    finally:
        _mark_stopped(aid)


def _run_benign(aid: str) -> None:
    base  = f"http://127.0.0.1:{PROXY_PORT}"
    paths = ["/ping", "/api/health", "/"]
    sess  = _req.Session()
    sess.headers.update({"User-Agent": "SentinelIDS/BenignSim", "X-Attack-Class": "BENIGN"})
    safe_print(f"[BENIGN] start ({aid})")
    for i in range(20):
        if _atk_stopped(aid): break
        try:
            sess.get(base + paths[i % len(paths)], timeout=1)
        except Exception:
            pass
        time.sleep(0.4)
    safe_print(f"[BENIGN] done ({aid})")
    _mark_stopped(aid)


# ═══════════════════════════════════════════════════════════════════════════════
# ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    safe_print("=" * 60)
    safe_print("  SENTINEL IDS  —  Proxy Service")
    safe_print(f"  Port      : http://0.0.0.0:{PROXY_PORT}")
    safe_print(f"  Victim    : {VICTIM_URL}")
    safe_print(f"  IDS Mode  : {_get_mode()}")
    safe_print(f"  ML Engine : {'OK' if _MODEL_OK else 'UNAVAILABLE (heuristic-only)'}")
    safe_print(f"  Npcap     : {'INSTALLED' if _npcap_installed() else 'not found (sample fallback)'}")
    safe_print(f"  Attacks   : {len(ATTACK_CONFIG)} types")
    safe_print("=" * 60)

    # Use Flask threaded server — Waitress is optional (no hard dependency)
    app.run(
        host        = "0.0.0.0",
        port        = PROXY_PORT,
        debug       = False,
        use_reloader= False,
        threaded    = True,
    )
