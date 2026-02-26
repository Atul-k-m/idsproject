# Sentinel IDS

A machine-learning-powered **Intrusion Detection System** with a live cyber-range simulator.  
Built for security research and academic demonstration using the CIC-IDS2017 dataset.

---

## What It Does

Sentinel IDS sits as a **reverse proxy** in front of a vulnerable web application. Every HTTP request that passes through it is:

1. **Feature-extracted** — 78 CIC-IDS2017 flow features are derived from the request
2. **Classified** — A hybrid ML pipeline scores the traffic for maliciousness
3. **Logged** — Every decision is streamed to a real-time monitoring dashboard
4. **Acted on** — In ACTIVE mode, high-risk requests are blocked before reaching the target

The dashboard also includes a **Cyber Range** — a built-in attack simulator that fires SQL injection, XSS, DoS, brute-force, and 15+ other attack patterns so you can watch the IDS detect them live.

---

## Architecture

```
Browser / Attacker
        │
        ▼
 ┌──────────────┐
 │  Proxy / IDS │  :5001   ← All traffic enters here
 │  (Sentinel)  │
 └──────┬───────┘
        │  inspects, scores, logs, optionally blocks
        ▼
 ┌──────────────┐
 │  Victim App  │  :6060   ← Intentionally vulnerable target (internal only)
 └──────────────┘

 ┌──────────────┐
 │  Brain (ML)  │  :5000   ← Model training, prediction API, SHAP explainer
 └──────────────┘

 ┌──────────────┐
 │  Dashboard   │  :3000   ← Next.js monitoring UI
 └──────────────┘
```

---

## Features

### Real-Time IDS Proxy
- Reverse proxy that intercepts every HTTP request
- Active mode (block) and Passive mode (log-only), togglable from the UI
- Risk scoring: 0–100 scale with ALLOW / FLAG / BLOCK decisions
- Heuristic boosters for SQL injection, XSS, and command injection patterns

### Hybrid ML Detection Pipeline
- **Random Forest** classifier trained on CIC-IDS2017 (78-feature flows)
- **Isolation Forest** ensemble — 3 specialized detectors (temporal, statistical, protocol)
- **AA-RF (Adaptive Anomaly-guided Random Forest)** — dynamic weighting between RF and IF
- **Zero-Day Detector** — One-Class SVM trained only on benign flows
- **SHAP Explainability** — per-prediction feature importance

### Cyber Range (Attack Simulator)
Simulate 18 attack categories against the victim app and watch classification in real time:

| Category | Attacks |
|---|---|
| Network / DoS | DDoS Volumetric, SYN Flood, DNS Tunnel, ARP Spoof, MITM, IP Spoof |
| Web Application | SQL Injection, XSS, Command Injection, XXE, SSRF, Deserialization |
| Identity & Auth | Brute Force, Credential Stuffing, Session Hijacking, Token Replay |
| Malware Ops | Ransomware, C2 Beacon, Fileless Malware |

### Analytics Dashboard (8 tabs)
- AA-RF hybrid architecture breakdown with real-time weights
- Ensemble IF contribution charts (per detector)
- Zero-day detection statistics and active learning queue
- SHAP feature importance per prediction
- Adversarial robustness curves (FGSM / PGD)
- Ablation study results
- Model performance metrics and learning curves
- Top-78 feature importance ranking

### Manual Test & Validation
- Inject custom 78-feature vectors and get instant predictions
- Quick-test presets for common attack types
- Batch testing with accuracy reports
- URL availability and latency checker

---

## ML Model Performance

Trained on CIC-IDS2017 (2.8M flows, 78 features, 15 attack classes):

| Metric | Value |
|---|---|
| Accuracy | 97.5% |
| F1-Score | 97.1% |
| False Positive Rate | 2.9% |
| Zero-Day Detection | 87.5% |

> ⚠️ These numbers are from in-sample evaluation on the CIC-IDS2017 dataset.  
> Real-world performance on live network traffic will vary.

---

## Tech Stack

| Layer | Technology |
|---|---|
| ML Engine | Python 3.11, scikit-learn, SHAP, NumPy, Pandas |
| API Services | Flask, Flask-CORS |
| Packet Capture | Scapy + Npcap (optional, admin required) |
| Frontend | Next.js 14, TypeScript, Tailwind CSS, Recharts |

---

## Installation

### Requirements
- Python 3.11+
- Node.js 18+
- Windows: [Npcap](https://npcap.com/) for live packet capture (optional)

### Backend
```powershell
cd backend
pip install -r requirements.txt
python start_all.py
```

Services:
- Brain (ML API): `http://localhost:5000`
- Proxy (IDS): `http://localhost:5001`
- Victim App: `http://localhost:6060`

### Frontend
```powershell
cd frontend
npm install
npm run dev
```

Dashboard: `http://localhost:3000`

---

## Usage

### Quick Start — Watch Live Detection
1. Start the backend: `python start_all.py`
2. Start the frontend: `npm run dev`
3. Open `http://localhost:3000`
4. Go to **Cyber Range** tab → pick an attack → click **Launch**
5. Watch logs populate in the dashboard in real time

### Switch to Active Mode (Blocking)
In the dashboard → Settings → toggle IDS Mode to **ACTIVE**.  
Requests with risk score > 60 will be blocked with a 403 before reaching the victim.

### Manual Prediction
Go to **Manual Test** tab → select an attack preset → click **Predict**.  
The results show RF label, risk score, SHAP explanation.

---

## Limitations

| Limitation | Detail |
|---|---|
| No live packet capture by default | Requires Npcap + admin rights on Windows. Falls back to pre-extracted sample features. |
| Logs are in-memory only | All traffic logs reset on restart. No persistent storage. |
| Victim app has no visible HTML UI | The vulnerable target is API-only; no browser-visible bank portal. |
| CIC-IDS2017 only | Model is not evaluated against UNSW-NB15, NSL-KDD, or live traffic. |

---

## Project Structure

```
idsm/
├── backend/
│   ├── app.py                      # Brain — ML training & prediction API (port 5000)
│   ├── proxy_service.py            # Proxy — IDS engine, logging, attack simulation (port 5001)
│   ├── victim_app.py               # Victim — vulnerable target app (port 6060)
│   ├── start_all.py                # Launches all three services
│   ├── model_engine.py             # Model training, feature config, sample management
│   ├── aa_rf_model.py              # AA-RF hybrid algorithm
│   ├── ensemble_isolation_forest.py # 3-model ensemble IF
│   ├── zero_day_detector.py        # One-Class SVM zero-day module
│   ├── xai_explainer.py            # SHAP-based explainability
│   ├── adversarial_robustness.py   # FGSM/PGD robustness testing
│   ├── feature_extractor.py        # Real-time Scapy-based packet feature extraction
│   └── models/                     # Persisted .pkl model files
│
├── frontend/
│   └── app/
│       └── components/
│           ├── CyberRange.tsx               # Attack simulator
│           ├── EnhancedAnalyticsDashboard.tsx # 8-tab analytics
│           ├── SystemStatusPanel.tsx        # Service health + model status
│           ├── ManualTestPage.tsx           # Custom feature vector testing
│           └── Home.tsx                    # Main landing + logs stream
│
└── data/
    └── MachineLearningCSV/         # CIC-IDS2017 raw dataset files
```

---

## Academic Context

**Institution:** BMS Institute of Technology & Management  
**Department:** Information Science & Engineering  
**Guide:** Sweta M S  
**Team:** Atul Kumar Mishra · Arnab Paul · Ankit Singh · Devansh Agarwal  
**Semester:** 5th (2024–25)
