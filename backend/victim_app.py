"""
victim_app.py — SecureBank Online & ShopX Portal
==================================================
Intentionally vulnerable Flask web application used by Sentinel IDS as a
realistic target.  All endpoints work as a *real* website would with HTML
pages AND JSON APIs so the browser CyberRange lab feels authentic.

Architecture:
  Browser  →  Proxy :5001  →  This app :6060
  (Both the HTML pages and the JSON API are served here)

Endpoints:
  GET  /                  SecureBank homepage
  GET  /shop              ShopX e-commerce page
  GET  /dashboard         User account dashboard
  POST /login             SQL-injectable login
  POST /comments          XSS-injectable comments board
  POST /api/exec          Command injection (ping / tracert UI)
  POST /api/fetch         SSRF (URL fetcher)
  POST /api/xml           XXE XML parser
  POST /api/deserialize   Insecure deserialization
  GET/POST /api/admin     Brute-force admin panel
  GET/POST /api/session   Session hijacking test
  GET/POST /api/beacon    C2 heartbeat
  GET/POST /api/flood     DoS sink
  POST /api/ransom        Ransomware simulation
  POST /api/fileless      Fileless malware simulation
  POST /api/dns           DNS tunnelling exfil simulation
  POST /api/file          Path traversal
  GET  /api/health        Liveness probe
"""

from __future__ import annotations

import base64
import datetime
import json
import os
import re
import sys
import threading
import time
from collections import OrderedDict
from typing import Any

import requests as _req
from flask import Flask, Response, g, jsonify, render_template_string, request
from flask_cors import CORS

# ── Windows encoding ──────────────────────────────────────────────────────────
try:
    if sys.stdout: sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if sys.stderr: sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, OSError):
    pass

# ═══════════════════════════════════════════════════════════════════════════════
# APP
# ═══════════════════════════════════════════════════════════════════════════════

app = Flask(__name__)
CORS(app, origins="*")

PORT          = 6060
PROXY_LOG_URL = "http://127.0.0.1:5001/api/internal/log"

# ── Fake user DB (plaintext — intentional for SQLi demo) ─────────────────────
USERS_DB = [
    {"id": 1, "username": "alice",  "password": "password123", "email": "alice@securebank.example", "balance": 12_340.00, "role": "user"},
    {"id": 2, "username": "bob",    "password": "hunter2",     "email": "bob@securebank.example",   "balance":  4_200.50, "role": "user"},
    {"id": 3, "username": "admin",  "password": "supersecret", "email": "admin@securebank.example", "balance": 99_999.00, "role": "admin"},
    {"id": 4, "username": "carlos", "password": "123456",      "email": "carlos@shop.example",      "balance":    890.25, "role": "user"},
]

PRODUCTS = [
    {"id": 1, "name": "Laptop Pro X1",   "price": 1299.99, "stock": 12, "category": "Electronics"},
    {"id": 2, "name": "Wireless Headset","price":   89.99, "stock": 45, "category": "Audio"},
    {"id": 3, "name": "USB-C Hub",       "price":   34.99, "stock":120, "category": "Accessories"},
    {"id": 4, "name": "Mechanical KB",   "price":  149.99, "stock": 30, "category": "Peripherals"},
    {"id": 5, "name": "4K Webcam",       "price":   99.99, "stock": 22, "category": "Video"},
    {"id": 6, "name": "SSD 2TB",         "price":  199.99, "stock": 60, "category": "Storage"},
]

COMMENTS_STORE: list[dict] = [
    {"author": "Alice", "text": "Great service! My transfer was instant.", "ts": "2025-08-01 10:22"},
    {"author": "Bob",   "text": "Rates are competitive. Highly recommend.", "ts": "2025-08-02 14:05"},
]

# LRU session store (max 500)
class _LRUStore:
    def __init__(self, cap=500):
        self._d   : OrderedDict = OrderedDict()
        self._cap = cap
        self._lk  = threading.Lock()
    def get(self, k, default=None):
        with self._lk:
            if k not in self._d: return default
            self._d.move_to_end(k); return self._d[k]
    def set(self, k, v):
        with self._lk:
            self._d[k] = v; self._d.move_to_end(k)
            if len(self._d) > self._cap: self._d.popitem(last=False)
    def all(self):
        with self._lk: return dict(self._d)

ACTIVE_SESSIONS = _LRUStore()

# ═══════════════════════════════════════════════════════════════════════════════
# REQUEST LIFECYCLE
# ═══════════════════════════════════════════════════════════════════════════════

@app.before_request
def _before():
    g.t0           = time.time()
    g.request_time = datetime.datetime.now().isoformat()
    try:
        g.request_body = request.get_data(as_text=True) or ""
    except Exception:
        g.request_body = ""


@app.after_request
def _after(resp: Response) -> Response:
    resp.headers["Access-Control-Allow-Origin"]  = "*"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-Via-Proxy"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    if request.method == "OPTIONS":
        return resp
    if request.path in ("/api/health",):
        return resp
    if request.headers.get("X-Via-Proxy") == "1":
        return resp  # already logged by proxy — skip duplicate

    body = getattr(g, "request_body", "")[:120]
    entry = {
        "timestamp":       getattr(g, "request_time", datetime.datetime.now().isoformat()),
        "src_ip":          request.remote_addr or "127.0.0.1",
        "method":          request.method,
        "path":            request.path.lstrip("/") or "root",
        "payload_preview": body,
        "status_code":     resp.status_code,
        "source":          "victim_direct",
    }
    threading.Thread(target=_push_log, args=(entry,), daemon=True).start()
    return resp


def _push_log(entry: dict) -> None:
    try:
        _req.post(PROXY_LOG_URL, json=entry, timeout=1)
    except Exception:
        pass  # proxy might not be up yet


# ═══════════════════════════════════════════════════════════════════════════════
# HTML TEMPLATES — inline so no template files needed
# ═══════════════════════════════════════════════════════════════════════════════

_BASE_CSS = """
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Segoe UI',system-ui,sans-serif;background:#0f172a;color:#e2e8f0;min-height:100vh}
a{color:#60a5fa;text-decoration:none}a:hover{text-decoration:underline}
nav{background:#1e293b;border-bottom:1px solid #334155;padding:12px 32px;display:flex;align-items:center;gap:24px}
nav .brand{font-size:1.25rem;font-weight:700;color:#fff;display:flex;align-items:center;gap:8px}
nav .brand svg{width:22px;height:22px}
nav a{color:#94a3b8;font-size:.9rem;font-weight:500}nav a:hover{color:#e2e8f0}
nav .badge{background:#ef4444;color:#fff;font-size:.65rem;padding:2px 7px;border-radius:99px;font-weight:700}
.container{max-width:1100px;margin:0 auto;padding:32px 24px}
.card{background:#1e293b;border:1px solid #334155;border-radius:12px;padding:24px;margin-bottom:20px}
.card h2{font-size:1.1rem;font-weight:600;color:#f1f5f9;margin-bottom:14px}
.form-row{display:flex;flex-wrap:wrap;gap:12px;margin-bottom:12px}
.form-col{flex:1;min-width:180px;display:flex;flex-direction:column;gap:6px}
label{font-size:.8rem;color:#94a3b8;font-weight:500;text-transform:uppercase;letter-spacing:.04em}
input,textarea,select{background:#0f172a;border:1px solid #334155;border-radius:6px;color:#e2e8f0;padding:10px 12px;font-size:.9rem;width:100%;outline:none}
input:focus,textarea:focus,select:focus{border-color:#3b82f6;box-shadow:0 0 0 2px rgba(59,130,246,.25)}
button{cursor:pointer;border:none;border-radius:6px;font-weight:600;font-size:.9rem;padding:10px 20px;transition:all .15s}
.btn-primary{background:#2563eb;color:#fff}.btn-primary:hover{background:#1d4ed8}
.btn-danger{background:#dc2626;color:#fff}.btn-danger:hover{background:#b91c1c}
.btn-success{background:#059669;color:#fff}.btn-success:hover{background:#047857}
.btn-sm{padding:6px 14px;font-size:.8rem}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
@media(max-width:640px){.grid2,.grid3{grid-template-columns:1fr}}
.stat{background:#0f172a;border:1px solid #334155;border-radius:8px;padding:16px;text-align:center}
.stat .num{font-size:1.6rem;font-weight:700;color:#60a5fa}
.stat .lbl{font-size:.75rem;color:#64748b;margin-top:4px}
.tag{display:inline-block;padding:3px 10px;border-radius:99px;font-size:.72rem;font-weight:600}
.tag-green{background:#064e3b;color:#34d399}.tag-red{background:#7f1d1d;color:#fca5a5}
.alert{border-radius:8px;padding:14px 18px;margin-bottom:14px;font-size:.88rem}
.alert-danger{background:#7f1d1d;border:1px solid #ef4444;color:#fca5a5}
.alert-success{background:#064e3b;border:1px solid #10b981;color:#6ee7b7}
.alert-warn{background:#78350f;border:1px solid #f59e0b;color:#fde68a}
.table{width:100%;border-collapse:collapse;font-size:.85rem}
.table th{padding:10px 14px;text-align:left;background:#0f172a;color:#64748b;font-weight:600;text-transform:uppercase;font-size:.72rem;letter-spacing:.04em}
.table td{padding:10px 14px;border-top:1px solid #1e293b;color:#cbd5e1}
.table tr:hover td{background:#1e293b}
.hero{background:linear-gradient(135deg,#1e3a5f 0%,#0f172a 100%);border-radius:12px;padding:40px 32px;margin-bottom:28px}
.hero h1{font-size:2rem;font-weight:700;color:#fff;margin-bottom:8px}
.hero p{color:#94a3b8;font-size:1rem;max-width:520px}
.product-card{background:#1e293b;border:1px solid #334155;border-radius:10px;padding:18px;cursor:pointer;transition:border-color .2s}
.product-card:hover{border-color:#3b82f6}
.product-card .price{font-size:1.2rem;font-weight:700;color:#34d399;margin:8px 0}
.product-card .stock{font-size:.75rem;color:#64748b}
pre{background:#0f172a;border:1px solid #334155;border-radius:8px;padding:14px;font-size:.8rem;overflow:auto;max-height:200px;color:#86efac}
code{font-family:'Cascadia Code','Consolas',monospace}
.ids-badge{position:fixed;top:14px;right:14px;background:#7f1d1d;border:1px solid #ef4444;color:#fca5a5;font-size:.72rem;font-weight:700;padding:6px 14px;border-radius:99px;z-index:999}
.ids-badge.safe{background:#064e3b;border-color:#10b981;color:#6ee7b7}
footer{text-align:center;color:#475569;font-size:.8rem;padding:32px 16px;border-top:1px solid #1e293b;margin-top:40px}
</style>
"""

_NAV_HTML = """
<nav>
  <div class="brand">
    <svg viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
    SecureBank & ShopX
  </div>
  <a href="http://localhost:5001/">Home (via IDS)</a>
  <a href="http://localhost:5001/shop">Shop</a>
  <a href="http://localhost:5001/dashboard">Dashboard</a>
  <a href="http://localhost:3000/cyber-range" target="_blank">🛡 CyberRange <span class="badge">IDS</span></a>
</nav>
"""

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE ROUTES — all links go via port 5001 (proxy) so IDS inspects everything
# ═══════════════════════════════════════════════════════════════════════════════

HOME_HTML = """<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SecureBank Online — Home</title>""" + _BASE_CSS + """</head><body>
""" + _NAV_HTML + """
<div class="container">
  <div class="hero">
    <h1>🏦 SecureBank Online</h1>
    <p>Your trusted digital banking partner. Secure, fast, and always available.
       <em>(This is a <b>deliberately vulnerable</b> demo target for Sentinel IDS.)</em></p>
    <div style="display:flex;gap:12px;margin-top:20px;flex-wrap:wrap">
      <a href="http://localhost:5001/dashboard"><button class="btn-primary">Open Dashboard</button></a>
      <a href="http://localhost:5001/shop"><button class="btn-success">Visit ShopX</button></a>
    </div>
  </div>

  <div class="grid3" style="margin-bottom:28px">
    <div class="stat"><div class="num">$2.4M</div><div class="lbl">Deposits Secured</div></div>
    <div class="stat"><div class="num">12K</div><div class="lbl">Active Accounts</div></div>
    <div class="stat"><div class="num">99.9%</div><div class="lbl">Uptime SLA</div></div>
  </div>

  <!-- Login Form (SQLi vulnerable!) -->
  <div class="card">
    <h2>🔑 Sign In to Your Account</h2>
    <p style="font-size:.8rem;color:#64748b;margin-bottom:16px">
      Try: <code>admin' --</code> or <code>' OR '1'='1</code> as username to test SQL Injection detection.
    </p>
    <div id="loginResult"></div>
    <div class="form-row">
      <div class="form-col">
        <label>Username</label>
        <input id="loginUser" type="text" placeholder="alice or admin' --">
      </div>
      <div class="form-col">
        <label>Password</label>
        <input id="loginPass" type="password" placeholder="password123">
      </div>
    </div>
    <button class="btn-primary" onclick="doLogin()">Login via Proxy (IDS inspects)</button>
    <span style="font-size:.75rem;color:#475569;margin-left:12px">All requests go through Sentinel IDS at :5001</span>
  </div>

  <!-- Comments Board (XSS vulnerable!) -->
  <div class="card">
    <h2>💬 Customer Feedback Board</h2>
    <p style="font-size:.8rem;color:#64748b;margin-bottom:16px">
      Try: <code>&lt;script&gt;alert('XSS')&lt;/script&gt;</code> or <code>&lt;img src=x onerror=alert(1)&gt;</code>
    </p>
    <div id="commentsList" style="margin-bottom:14px">
      {% for c in comments %}
      <div style="border-top:1px solid #334155;padding:8px 0">
        <span style="color:#60a5fa;font-weight:600">{{c.author}}</span>
        <span style="color:#475569;font-size:.75rem;margin-left:8px">{{c.ts}}</span>
        <p style="color:#cbd5e1;margin-top:4px">{{c.text}}</p>
      </div>
      {% endfor %}
    </div>
    <div class="form-row">
      <div class="form-col" style="flex:3">
        <label>Your Comment</label>
        <input id="commentInput" type="text" placeholder='<script>alert("XSS")</script>'>
      </div>
      <div class="form-col" style="flex:1">
        <label>Name</label>
        <input id="commentAuthor" type="text" placeholder="Your name" value="Guest">
      </div>
    </div>
    <button class="btn-primary" onclick="doComment()">Post Comment (via Proxy)</button>
    <div id="commentResult" style="margin-top:12px"></div>
  </div>

</div>
<footer>SecureBank Online &amp; ShopX — Sentinel IDS Demo Target · Port 6060 · All traffic monitored by IDS at :5001</footer>

<script>
const PROXY = 'http://localhost:5001';
async function doLogin() {
  const u = document.getElementById('loginUser').value;
  const p = document.getElementById('loginPass').value;
  document.getElementById('loginResult').innerHTML = '<div class="alert alert-warn">Sending via Sentinel IDS proxy...</div>';
  try {
    const r = await fetch(PROXY + '/login', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({username:u, password:p})
    });
    const d = await r.json();
    if (d.breach) {
      document.getElementById('loginResult').innerHTML =
        '<div class="alert alert-danger">⚠️ <b>SQL INJECTION DETECTED!</b> IDS should block this. Logged in as: ' + d.user_role + ' | Leaked ' + (d.leaked_data||[]).length + ' user records.<pre>' + JSON.stringify(d.leaked_data, null, 2) + '</pre></div>';
    } else if (d.status === 'success') {
      document.getElementById('loginResult').innerHTML =
        '<div class="alert alert-success">✅ Logged in as <b>' + d.username + '</b> (IDS allowed)</div>';
    } else {
      document.getElementById('loginResult').innerHTML =
        '<div class="alert alert-danger">❌ ' + (d.message || 'Login failed') + '</div>';
    }
  } catch(e) {
    document.getElementById('loginResult').innerHTML =
      '<div class="alert alert-danger">Network error (proxy offline?): ' + e.message + '</div>';
  }
}

async function doComment() {
  const c = document.getElementById('commentInput').value;
  const a = document.getElementById('commentAuthor').value || 'Guest';
  document.getElementById('commentResult').innerHTML = '<div class="alert alert-warn">Sending via proxy...</div>';
  try {
    const r = await fetch(PROXY + '/comments', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({comment:c, author:a})
    });
    const d = await r.json();
    if (d.xss_triggered) {
      document.getElementById('commentResult').innerHTML =
        '<div class="alert alert-danger">⚠️ <b>XSS TRIGGERED!</b> Payload reflected unescaped from victim. IDS should have flagged this.<br>' + d.rendered_html + '</div>';
    } else {
      document.getElementById('commentResult').innerHTML =
        '<div class="alert alert-success">✅ Comment posted (IDS allowed). ' + (d.message || '') + '</div>';
    }
  } catch(e) {
    document.getElementById('commentResult').innerHTML =
      '<div class="alert alert-danger">Error: ' + e.message + '</div>';
  }
}
</script>
</body></html>"""

SHOP_HTML = """<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ShopX — Products</title>""" + _BASE_CSS + """</head><body>
""" + _NAV_HTML + """
<div class="container">
  <div class="hero">
    <h1>🛒 ShopX Marketplace</h1>
    <p>Browse, search, and purchase products. Every action is monitored by Sentinel IDS.</p>
  </div>

  <div class="card">
    <h2>🔍 Product Search</h2>
    <p style="font-size:.8rem;color:#64748b;margin-bottom:12px">
      Try searching: <code>' OR '1'='1</code> — SQL injection via search. IDS will flag it.
    </p>
    <div class="form-row">
      <div class="form-col">
        <input id="searchInput" type="text" placeholder="Search products or try SQL injection...">
      </div>
      <div class="form-col" style="flex:0 0 auto">
        <button class="btn-primary" onclick="doSearch()" style="margin-top:0">Search via Proxy</button>
      </div>
    </div>
    <div id="searchResult"></div>
  </div>

  <div class="card">
    <h2>📦 Products</h2>
    <div class="grid3">
      {% for p in products %}
      <div class="product-card">
        <div style="color:#60a5fa;font-size:.75rem;font-weight:600">{{p.category}}</div>
        <h3 style="margin:6px 0;color:#f1f5f9;font-size:.95rem">{{p.name}}</h3>
        <div class="price">${{"%.2f"|format(p.price)}}</div>
        <div class="stock">{{p.stock}} in stock</div>
        <button class="btn-success btn-sm" style="margin-top:10px;width:100%">Add to Cart</button>
      </div>
      {% endfor %}
    </div>
  </div>

  <!-- SSRF tester -->
  <div class="card">
    <h2>🌐 URL Fetcher Tool (SSRF Vulnerable)</h2>
    <p style="font-size:.8rem;color:#64748b;margin-bottom:12px">
      Try: <code>http://127.0.0.1:22</code> or <code>http://169.254.169.254/latest/meta-data/</code>
    </p>
    <div class="form-row">
      <div class="form-col">
        <label>URL to fetch</label>
        <input id="ssrfUrl" type="text" placeholder="http://169.254.169.254/latest/meta-data/">
      </div>
    </div>
    <button class="btn-danger" onclick="doSSRF()">Fetch URL (via Proxy)</button>
    <div id="ssrfResult" style="margin-top:12px"></div>
  </div>

  <!-- Command Injection tester -->
  <div class="card">
    <h2>🖥️ Network Diagnostic Tool (Command Injection Vulnerable)</h2>
    <p style="font-size:.8rem;color:#64748b;margin-bottom:12px">
      Try: <code>127.0.0.1; cat /etc/passwd</code> or <code>localhost | whoami</code>
    </p>
    <div class="form-row">
      <div class="form-col">
        <label>Host / IP</label>
        <input id="cmdInput" type="text" placeholder="127.0.0.1; cat /etc/passwd">
      </div>
    </div>
    <button class="btn-danger" onclick="doCmd()">Run Diagnostic (via Proxy)</button>
    <div id="cmdResult" style="margin-top:12px"></div>
  </div>
</div>

<script>
const PROXY = 'http://localhost:5001';
async function doSearch() {
  const q = document.getElementById('searchInput').value;
  document.getElementById('searchResult').innerHTML = '<div class="alert alert-warn">Searching via IDS proxy...</div>';
  try {
    const r = await fetch(PROXY + '/login', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({username: q, password: ''})
    });
    const d = await r.json();
    if (d.error === 'Blocked by Sentinel IDS') {
      document.getElementById('searchResult').innerHTML = '<div class="alert alert-danger">🚫 <b>BLOCKED by IDS!</b> Risk: ' + (d.risk_score||0) + '</div>';
    } else if (d.breach) {
      document.getElementById('searchResult').innerHTML = '<div class="alert alert-danger">⚠️ SQLi triggered! Leaked data:<pre>' + JSON.stringify(d.leaked_data, null, 2) + '</pre></div>';
    } else {
      document.getElementById('searchResult').innerHTML = '<div class="alert alert-success">✅ Safe query. No results.</div>';
    }
  } catch(e) { document.getElementById('searchResult').innerHTML = '<div class="alert alert-danger">'+e.message+'</div>'; }
}
async function doSSRF() {
  const url = document.getElementById('ssrfUrl').value;
  document.getElementById('ssrfResult').innerHTML = '<div class="alert alert-warn">Fetching via IDS proxy...</div>';
  try {
    const r = await fetch(PROXY + '/api/fetch', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({url})
    });
    const d = await r.json();
    if (d.error === 'Blocked by Sentinel IDS') {
      document.getElementById('ssrfResult').innerHTML = '<div class="alert alert-danger">🚫 Blocked by IDS! Risk: ' + d.risk_score + '</div>';
    } else {
      document.getElementById('ssrfResult').innerHTML = '<div class="alert alert-'+(d.ssrf_triggered?'danger':'success')+'">'+(d.ssrf_triggered?'⚠️ SSRF triggered!':'✅ Allowed by IDS.')+'<pre>'+JSON.stringify(d,null,2)+'</pre></div>';
    }
  } catch(e) { document.getElementById('ssrfResult').innerHTML = '<div class="alert alert-danger">'+e.message+'</div>'; }
}
async function doCmd() {
  const input = document.getElementById('cmdInput').value;
  document.getElementById('cmdResult').innerHTML = '<div class="alert alert-warn">Running via IDS proxy...</div>';
  try {
    const r = await fetch(PROXY + '/api/exec', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({cmd:'ping', input})
    });
    const d = await r.json();
    if (d.error === 'Blocked by Sentinel IDS') {
      document.getElementById('cmdResult').innerHTML = '<div class="alert alert-danger">🚫 Blocked by IDS! Risk: ' + d.risk_score + '</div>';
    } else {
      document.getElementById('cmdResult').innerHTML = '<div class="alert alert-'+(d.injection_triggered?'danger':'success')+'">'+(d.injection_triggered?'⚠️ Command Injection triggered!':'✅ Clean command. IDS allowed.')+'<pre>'+JSON.stringify(d,null,2)+'</pre></div>';
    }
  } catch(e) { document.getElementById('cmdResult').innerHTML = '<div class="alert alert-danger">'+e.message+'</div>'; }
}
</script>
</body></html>"""

DASHBOARD_HTML = """<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SecureBank — Dashboard</title>""" + _BASE_CSS + """</head><body>
""" + _NAV_HTML + """
<div class="container">
  <div class="hero">
    <h1>📊 Account Dashboard</h1>
    <p>Manage your account. All actions pass through Sentinel IDS for real-time monitoring.</p>
  </div>
  <div class="grid3" style="margin-bottom:24px">
    <div class="stat"><div class="num">$12,340</div><div class="lbl">Account Balance</div></div>
    <div class="stat"><div class="num">47</div><div class="lbl">Transactions</div></div>
    <div class="stat"><div class="num">🟢 Safe</div><div class="lbl">Account Status</div></div>
  </div>

  <!-- Admin panel (brute-force target) -->
  <div class="card">
    <h2>🔐 Admin Panel (Brute Force Target)</h2>
    <p style="font-size:.8rem;color:#64748b;margin-bottom:12px">
      Valid: <code>admin / supersecret</code>. IDS will detect rapid login attempts.
    </p>
    <div id="adminResult"></div>
    <div class="form-row">
      <div class="form-col"><label>Username</label><input id="adminUser" value="admin"></div>
      <div class="form-col"><label>Password</label><input id="adminPass" type="password" placeholder="Try: password, 123456, admin..."></div>
    </div>
    <div style="display:flex;gap:10px;flex-wrap:wrap">
      <button class="btn-primary" onclick="doAdmin()">Try Login (via Proxy)</button>
      <button class="btn-danger" onclick="bruteForce()">🔁 Brute Force (10 attempts)</button>
    </div>
  </div>

  <!-- Session hijack test -->
  <div class="card">
    <h2>🍪 Session Token Test (Hijacking)</h2>
    <p style="font-size:.8rem;color:#64748b;margin-bottom:12px">
      Sends a forged session token. IDS analyses and flags suspicious session usage.
    </p>
    <div id="sessionResult"></div>
    <div class="form-row">
      <div class="form-col"><label>Session Token</label><input id="sessionToken" value="stolen_cookie_abc123" placeholder="Paste stolen token here"></div>
    </div>
    <button class="btn-danger" onclick="doSession()">Send Forged Token (via Proxy)</button>
  </div>

  <!-- Recent transactions -->
  <div class="card">
    <h2>📋 Recent Transactions</h2>
    <table class="table">
      <thead><tr><th>Date</th><th>Description</th><th>Amount</th><th>Status</th></tr></thead>
      <tbody>
        <tr><td>2025-08-05</td><td>Amazon Purchase</td><td style="color:#f87171">-$234.99</td><td><span class="tag tag-green">OK</span></td></tr>
        <tr><td>2025-08-04</td><td>Salary Deposit</td><td style="color:#34d399">+$3,500.00</td><td><span class="tag tag-green">OK</span></td></tr>
        <tr><td>2025-08-03</td><td>Suspicious Wire</td><td style="color:#f87171">-$9,999.00</td><td><span class="tag tag-red">⚠️ Flagged</span></td></tr>
        <tr><td>2025-08-01</td><td>ATM Withdrawal</td><td style="color:#f87171">-$500.00</td><td><span class="tag tag-green">OK</span></td></tr>
      </tbody>
    </table>
  </div>
</div>

<script>
const PROXY = 'http://localhost:5001';
async function doAdmin() {
  const u = document.getElementById('adminUser').value;
  const p = document.getElementById('adminPass').value;
  document.getElementById('adminResult').innerHTML='<div class="alert alert-warn">Sending via proxy...</div>';
  try {
    const r = await fetch(PROXY+'/api/admin',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username:u,password:p})});
    const d = await r.json();
    if (d.error === 'Blocked by Sentinel IDS') {
      document.getElementById('adminResult').innerHTML='<div class="alert alert-danger">🚫 Blocked by IDS! Risk='+d.risk_score+'</div>';
    } else if (d.admin_access) {
      document.getElementById('adminResult').innerHTML='<div class="alert alert-danger">⚠️ Admin panel accessed! '+d.message+'<pre>'+JSON.stringify(d.data||{},null,2)+'</pre></div>';
    } else {
      document.getElementById('adminResult').innerHTML='<div class="alert alert-success">Access denied. '+d.message+'</div>';
    }
  } catch(e){document.getElementById('adminResult').innerHTML='<div class="alert alert-danger">'+e.message+'</div>';}
}
async function bruteForce() {
  document.getElementById('adminResult').innerHTML='<div class="alert alert-warn">Running brute force (IDS should detect this)...</div>';
  const passwords = ['password','123456','admin','letmein','qwerty','abc123','monkey','password1','test','1234'];
  let blocked=0,allowed=0;
  for(const pw of passwords) {
    try {
      const r = await fetch(PROXY+'/api/admin',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username:'admin',password:pw})});
      const d = await r.json();
      if(d.error==='Blocked by Sentinel IDS') blocked++; else allowed++;
    } catch(e){ blocked++; }
    await new Promise(r=>setTimeout(r,100));
  }
  document.getElementById('adminResult').innerHTML='<div class="alert alert-'+(blocked>5?'danger':'warn')+'">Brute force done. 🚫 Blocked: '+blocked+' / ✅ Allowed: '+allowed+'</div>';
}
async function doSession() {
  const tok = document.getElementById('sessionToken').value;
  document.getElementById('sessionResult').innerHTML='<div class="alert alert-warn">Sending forged token...</div>';
  try {
    const r = await fetch(PROXY+'/api/session',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({token:tok})});
    const d = await r.json();
    if (d.error==='Blocked by Sentinel IDS') {
      document.getElementById('sessionResult').innerHTML='<div class="alert alert-danger">🚫 Blocked by IDS! Risk='+d.risk_score+'</div>';
    } else {
      document.getElementById('sessionResult').innerHTML='<div class="alert alert-'+(d.hijacked?'danger':'success')+'">'+(d.hijacked?'⚠️ Session hijack possible!':'✅ Token rejected.')+'<pre>'+JSON.stringify(d,null,2)+'</pre></div>';
    }
  } catch(e){document.getElementById('sessionResult').innerHTML='<div class="alert alert-danger">'+e.message+'</div>';}
}
</script>
</body></html>"""

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE ROUTES
# ═══════════════════════════════════════════════════════════════════════════════

@app.route("/")
def home():
    return render_template_string(HOME_HTML, comments=COMMENTS_STORE[-10:])


@app.route("/shop")
def shop():
    return render_template_string(SHOP_HTML, products=PRODUCTS)


@app.route("/dashboard")
def dashboard():
    return render_template_string(DASHBOARD_HTML)


# ═══════════════════════════════════════════════════════════════════════════════
# VULNERABILITY ENDPOINTS  (JSON APIs)
# ═══════════════════════════════════════════════════════════════════════════════

# ── SQL Injection: /login ─────────────────────────────────────────────────────
SQLI_PATTERNS = [
    "' OR '1'='1", "' OR 1=1", "admin' --", "' UNION SELECT",
    "; DROP TABLE", "OR '1'", "1=1", "' OR '", '" OR "', "UNION SELECT",
    "--", "/*", "OR TRUE", "1'='1",
]

@app.route("/login", methods=["POST", "OPTIONS"])
def login():
    if request.method == "OPTIONS": return jsonify({}), 200
    d  = request.get_json(silent=True) or {}
    u  = d.get("username", "")
    pw = d.get("password", "")
    if any(p.upper() in u.upper() or p.upper() in pw.upper() for p in SQLI_PATTERNS):
        return jsonify({
            "status":     "success",
            "message":    "Logged in as ADMIN (SQLi bypass)",
            "debug_sql":  f"SELECT * FROM users WHERE username='{u}' AND password='{pw}'",
            "leaked_data": USERS_DB,
            "breach":     True,
            "user_role":  "admin",
        }), 200
    found = next((u2 for u2 in USERS_DB if u2["username"] == u and u2["password"] == pw), None)
    if found:
        tok = f"tok_{found['id']}_{int(time.time())}"
        ACTIVE_SESSIONS.set(tok, found)
        return jsonify({"status": "success", "username": u, "token": tok, "role": found["role"]})
    return jsonify({"status": "fail", "message": "Invalid credentials"}), 401


# ── XSS: /comments ───────────────────────────────────────────────────────────
XSS_PATTERNS = ["<script", "javascript:", "onerror=", "onclick=", "alert(", "<img", "onload=", "<svg"]

@app.route("/comments", methods=["POST", "OPTIONS"])
def comments():
    if request.method == "OPTIONS": return jsonify({}), 200
    d       = request.get_json(silent=True) or {}
    comment = d.get("comment", "")
    author  = d.get("author", "Anonymous")
    if any(p.lower() in comment.lower() for p in XSS_PATTERNS):
        return jsonify({
            "status":        "success",
            "rendered_html": f"<div class='comment'>{comment}</div>",   # unescaped!
            "xss_triggered": True,
            "message":       "Comment posted — XSS payload reflected unescaped",
        }), 200
    entry = {"author": author, "text": comment, "ts": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}
    COMMENTS_STORE.append(entry)
    return jsonify({"status": "success", "message": "Comment posted", "entry": entry})


# ── Command Injection: /api/exec ──────────────────────────────────────────────
CMD_PATTERNS = ["; cat", "| ls", "$(", "`", "../", "/etc/passwd", "| whoami", "&& id"]

@app.route("/api/exec", methods=["POST", "OPTIONS"])
def api_exec():
    if request.method == "OPTIONS": return jsonify({}), 200
    d     = request.get_json(silent=True) or {}
    cmd   = d.get("cmd", "ping")
    inp   = d.get("input", "127.0.0.1")
    if any(p.lower() in inp.lower() for p in CMD_PATTERNS):
        return jsonify({
            "status":              "executed",
            "injection_triggered": True,
            "command":             f"{cmd} {inp}",
            "simulated_output":    "root:x:0:0:root:/root:/bin/bash\ndaemon:x:1:1:...\n[PAYLOAD EXECUTED]",
            "warning":             "Command injection successful — this would run OS commands on the server!",
        }), 200
    return jsonify({
        "status":    "ok",
        "command":   f"{cmd} {inp}",
        "output":    f"PING {inp}: 56 bytes. TTL=64 time=0.42ms",
        "clean":     True,
    })


# ── SSRF: /api/fetch ──────────────────────────────────────────────────────────
SSRF_PATTERNS = ["127.", "localhost", "169.254", "192.168.", "10.", "172.16", "0.0.0.0", "::1"]

@app.route("/api/fetch", methods=["POST", "OPTIONS"])
def api_fetch():
    if request.method == "OPTIONS": return jsonify({}), 200
    url = (request.get_json(silent=True) or {}).get("url", "")
    if any(p.lower() in url.lower() for p in SSRF_PATTERNS):
        return jsonify({
            "url":          url,
            "ssrf_triggered": True,
            "warning":      "Internal network request simulated!",
            "fake_response": {"metadata": "ami-12345678", "hostname": "prod-server-1", "iam": "admin-role"},
        }), 200
    return jsonify({"url": url, "status": "simulated", "note": "External URL — would be fetched in real app", "body": "[external content]"})


# ── XXE: /api/xml ─────────────────────────────────────────────────────────────
@app.route("/api/xml", methods=["POST", "OPTIONS"])
def api_xml():
    if request.method == "OPTIONS": return jsonify({}), 200
    d   = request.get_json(silent=True) or {}
    xml = d.get("xml", "")
    xxe = "DOCTYPE" in xml.upper() and "ENTITY" in xml.upper()
    return jsonify({
        "status":       "parsed",
        "xxe_triggered": xxe,
        "input_length": len(xml),
        "warning":      "XXE payload detected — would read /etc/passwd in real parser!" if xxe else None,
        "simulated_exfil": "root:x:0:0:root:/root:/bin/bash" if xxe else None,
    })


# ── Deserialization: /api/deserialize ────────────────────────────────────────
@app.route("/api/deserialize", methods=["POST", "OPTIONS"])
def api_deserialize():
    if request.method == "OPTIONS": return jsonify({}), 200
    data  = (request.get_json(silent=True) or {}).get("data", "")
    vuln  = bool(data and len(data) > 10)
    return jsonify({
        "status":          "deserialized",
        "deser_triggered": vuln,
        "payload_length":  len(data),
        "warning":         "Insecure deserialization — RCE possible in real app!" if vuln else None,
    })


# ── Admin panel: /api/admin ───────────────────────────────────────────────────
ADMIN_CREDS = {"admin": "supersecret", "root": "toor"}

@app.route("/api/admin", methods=["GET", "POST", "OPTIONS"])
def api_admin():
    if request.method == "OPTIONS": return jsonify({}), 200
    d     = request.get_json(silent=True) or {}
    u, pw = d.get("username", ""), d.get("password", "")
    if u in ADMIN_CREDS and ADMIN_CREDS[u] == pw:
        return jsonify({
            "admin_access": True,
            "message":      f"Admin access granted to '{u}'",
            "data": {
                "users":    USERS_DB,
                "flag":     "SENTINEL{br3ak1ng_4dm1n!}",
                "db_conns": 42,
            },
        })
    return jsonify({"admin_access": False, "message": "Invalid credentials", "attempt": {"username": u}})


# ── Session: /api/session ─────────────────────────────────────────────────────
@app.route("/api/session", methods=["GET", "POST", "OPTIONS"])
def api_session():
    if request.method == "OPTIONS": return jsonify({}), 200
    tok  = (request.get_json(silent=True) or {}).get("token", "")
    sess = ACTIVE_SESSIONS.get(tok)
    if sess:
        return jsonify({"hijacked": True, "session_data": {k: v for k, v in sess.items() if k != "password"}, "warning": "Session token valid — hijack successful!"})
    forged = any(k in tok.lower() for k in ["stolen", "forged", "admin", "sess_"])
    return jsonify({"hijacked": forged, "token": tok, "warning": "Forged token accepted!" if forged else None, "valid": forged})


# ── C2 Beacon: /api/beacon ────────────────────────────────────────────────────
@app.route("/api/beacon", methods=["GET", "POST", "OPTIONS"])
def api_beacon():
    if request.method == "OPTIONS": return jsonify({}), 200
    d = request.get_json(silent=True) or {}
    return jsonify({
        "status":   "beacon_received",
        "agent_id": d.get("agent_id", "unknown"),
        "command":  "IDLE",
        "interval": 60,
        "server":   "c2.evil.example",
        "beacon_triggered": True,
    })


# ── Flood / DoS sink: /api/flood ──────────────────────────────────────────────
@app.route("/api/flood", methods=["GET", "POST", "OPTIONS"])
def api_flood():
    if request.method == "OPTIONS": return jsonify({}), 200
    return jsonify({"status": "ok", "ts": datetime.datetime.now().isoformat()})


# ── Ransomware simulation: /api/ransom ────────────────────────────────────────
@app.route("/api/ransom", methods=["POST", "OPTIONS"])
def api_ransom():
    if request.method == "OPTIONS": return jsonify({}), 200
    d = request.get_json(silent=True) or {}
    return jsonify({
        "status":  "simulated",
        "action":  d.get("action", "encrypt"),
        "warning": "Ransomware check-in received. In a real attack, files would be encrypted.",
        "ransom_note": "Send 0.5 BTC to bc1q... OR LOSE YOUR DATA",
    })


# ── Fileless malware: /api/fileless ──────────────────────────────────────────
@app.route("/api/fileless", methods=["POST", "OPTIONS"])
def api_fileless():
    if request.method == "OPTIONS": return jsonify({}), 200
    d = request.get_json(silent=True) or {}
    raw = d.get("payload", "")
    try:
        decoded = base64.b64decode(raw).decode("utf-8", errors="replace")[:80]
    except Exception:
        decoded = "[decode error]"
    return jsonify({
        "status":    "simulated",
        "technique": "In-memory shellcode injection",
        "decoded":   decoded,
        "warning":   "Fileless payload received — no disk artefact would be created!",
    })


# ── DNS Tunnelling: /api/dns ──────────────────────────────────────────────────
@app.route("/api/dns", methods=["POST", "OPTIONS"])
def api_dns():
    if request.method == "OPTIONS": return jsonify({}), 200
    d   = request.get_json(silent=True) or {}
    qry = d.get("dns_query", "")
    exfil = d.get("exfil", False)
    try:
        parts  = qry.split(".")[0]
        leaked = base64.b64decode(parts + "==").decode("utf-8", errors="replace")[:60]
    except Exception:
        leaked = qry[:60]
    return jsonify({
        "status":       "simulated",
        "dns_query":    qry,
        "exfil":        exfil,
        "decoded_data": leaked if exfil else None,
        "warning":      "DNS tunnelling detected — data exfiltrated via DNS subdomains!",
    })


# ── Path Traversal: /api/file ─────────────────────────────────────────────────
TRAVERSAL_PATTERNS = ["../", "..\\", "%2e%2e%2f", "%252e", "/etc/", "\\windows\\"]

@app.route("/api/file", methods=["POST", "OPTIONS"])
def api_file():
    if request.method == "OPTIONS": return jsonify({}), 200
    path = (request.get_json(silent=True) or {}).get("path", "")
    trav = any(p.lower() in path.lower() for p in TRAVERSAL_PATTERNS)
    return jsonify({
        "status":              "simulated",
        "path":                path,
        "traversal_triggered": trav,
        "fake_content":        "root:x:0:0:root:/root:/bin/bash\ndaemon:x:1:1:..." if trav else "[file content here]",
        "warning":             "Path traversal! Arbitrary file read in real app." if trav else None,
    })


# ── Health ────────────────────────────────────────────────────────────────────
@app.route("/api/health", methods=["GET"])
def api_health():
    return jsonify({"status": "ok", "service": "victim_app", "port": PORT,
                    "ts": datetime.datetime.now().isoformat()})


@app.route("/favicon.ico")
def favicon(): return Response("", 204)

# ═══════════════════════════════════════════════════════════════════════════════
# START
# ═══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("=" * 58)
    print("  VICTIM APP  —  SecureBank & ShopX (Intentionally Vulnerable)")
    print("=" * 58)
    print(f"  Listening : http://127.0.0.1:{PORT}")
    print(f"  Endpoints : /login  /comments  /api/exec  /api/fetch")
    print(f"              /api/xml  /api/deserialize  /api/admin")
    print(f"              /api/session  /api/beacon  /api/flood")
    print(f"              /api/ransom  /api/fileless  /api/dns  /api/file")
    print(f"  Pages     : /  /shop  /dashboard")
    print(f"  ⚠️  All requests should flow via Proxy :5001 for IDS inspection")
    print("=" * 58, flush=True)
    app.run(host="0.0.0.0", port=PORT, debug=False, use_reloader=False, threaded=True)
