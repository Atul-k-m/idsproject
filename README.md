# Sentinel IDS

A machine-learning **intrusion detection system** trained on CIC-IDS2017. It runs in two modes:

1. **Network lab (real packets).** A Docker lab with an attacker, a victim, a benign client and a sensor
   on one bridge. Real tools (nmap, hping3, slowhttptest, hydra, arpspoof, a DNS tunnel) attack the victim.
   The sensor captures with tcpdump, converts the pcaps to the 78 CIC-IDS2017 flow features with
   CICFlowMeter, and the models score every flow. Detections stream to the dashboard.
2. **Reverse proxy (HTTP).** Sentinel sits in front of a vulnerable web app, scores each request, logs it to the
   dashboard and, in ACTIVE mode, blocks high-risk requests. The **Cyber Range** fires simulated web, auth and
   malware requests through it.

All performance numbers below were measured by scripts in this repo; see [eval/RESULTS.md](eval/RESULTS.md).

---

## Architecture

```
 NETWORK LAB (Docker, lab/)                                   REVERSE PROXY (backend/)

 attacker ──┐                                                 Browser / Cyber Range
 client  ───┼── lab bridge (internal, hub mode) ──┐                    │
 victim  ───┘                                     │                    ▼
                                                  ▼            ┌──────────────┐
                                     sensor: tcpdump           │ Proxy / IDS  │ :5001 ──► Victim app :6060
                                       -> CICFlowMeter (Java)  │  /api/logs   │
                                       -> ARP / DNS rules      │  /api/sensor │◄── sensor posts flows + alerts
                                                  │            └──────┬───────┘
                                                  └──── flows ────────┘
                                                                      │ 78 features -> RF + IsolationForest (ACG)
                                                                      ▼
                                                               Dashboard :3000  (Network Lab, Cyber Range, ...)
 Brain (ML API, training, SHAP) :5000
```

---

## Network lab

| Scenario | Tool on the attacker | Detected by |
|---|---|---|
| Port scan | `nmap -sS`, `-sT`, `-sF`, `-sX`, `-sV` | flow model |
| SYN flood | `hping3 -S -i u500 -c 40000` (~2,000 SYN/s) | flow model |
| Slowloris | `slowhttptest -H -c 400` | flow model |
| SSH brute force | `hydra -t 4 ssh://victim` | flow model |
| FTP brute force | `hydra -t 8 ftp://victim` | flow model |
| DNS tunnelling | base32 data in TXT queries, victim -> attacker:53 | flow model + DNS rule |
| ARP spoofing | `arpspoof -t victim -r client` | ARP rule (ARP never becomes a flow) |

- **Capture.** A Linux bridge forwards unicast only to the owning port, so a one-shot `hubmode` container sets
  the bridge's MAC ageing time to 0 and the bridge floods every frame to every port (a software SPAN port).
  `run_lab.py` checks that the sensor really sees client <-> victim unicast before it starts.
- **Flows.** The sensor builds the original Java CICFlowMeter v4 (pinned commit, log4j-core bumped to 2.17.1).
  The Python port (`pip install cicflowmeter`) was rejected: it measures whole-frame lengths instead of
  payload and uses a 5 ms activity timeout instead of 5 s, so its features do not match the training data.
  `backend/flow_features.py` maps the v4 column names onto the 78 CIC-IDS2017 columns and fails loudly if any
  feature is missing.
- **Packet rules.** ARP spoofing (a binding changes, or one MAC claims two IPs) and DNS tunnelling (long
  high-entropy labels, or a burst of distinct subdomains) are detected from packets. The thresholds were
  fixed before any lab run.
- **Ground truth** comes from the topology: attacker flows belong to the attack that was running, client <->
  victim flows are benign. The lab traffic is never used for training.

```powershell
python eval/train_flow_model.py     # once: fit the flow models on CIC-IDS2017 (~3 min)
cd backend; python start_all.py     # optional: live view in the dashboard's Network Lab tab
python lab/run_lab.py               # build the lab, run every scenario, evaluate (~11 min)
```

Details: [lab/README.md](lab/README.md).

---

## Measured performance

Model (same design as `model_engine.py`): StandardScaler + RandomForest (100 trees, depth 15, balanced class
weights) + IsolationForest (contamination 0.1) + the ACG hybrid blend. An alert means the RF predicts an attack
class, or hybrid risk >= 35 (the proxy's FLAG threshold). Data: all 8 CIC-IDS2017 MachineLearningCVE CSVs,
2,827,876 rows after dropping 2,867 rows with NaN/inf. No SMOTE.

### CIC-IDS2017, random 70/30 split (stratified)

| Metric | Value |
|---|---|
| Accuracy (15 classes) | 99.05% |
| Macro F1 | 0.792 |
| Attack detection rate (any attack class) | 99.95% |
| False-positive rate on benign flows | 1.12% |
| Test rows that are exact copies of a training row | 13.8% (accuracy on the rest: 99.01%) |

The weak classes are Bot (precision 0.111), Web Attack XSS (0.103), Sql Injection (0.176) and Brute Force (0.468).

### CIC-IDS2017, day hold-out (train on four days, test on the fifth)

Each day has its own attack types, so every attack in the held-out day is one the model never saw.

| Held-out day | Unseen attacks | Attack flows | Detected (RF) | Detected (hybrid) | Benign false positives (RF) |
|---|---|---|---|---|---|
| Monday | none (benign only) | 0 | n/a | n/a | 0.97% |
| Tuesday | FTP-Patator, SSH-Patator | 13,832 | 11.6% | 11.6% | 1.15% |
| Wednesday | DoS Hulk, GoldenEye, slowloris, Slowhttptest, Heartbleed | 251,723 | 0.6% | 0.7% | 0.95% |
| Thursday | Web attacks, Infiltration | 2,216 | 1.1% | 1.1% | 1.40% |
| Friday | DDoS, PortScan, Bot | 288,785 | 7.5% | 17.1% | 0.48% |

The supervised model recognises attacks it was trained on, not new ones. The Isolation Forest adds some
recall on unseen DDoS (16.9% -> 38.4% of DDoS flows) at almost no extra false-positive cost.

### Docker lab (real packets)

Not measured yet: Docker was not installed on the development machine when the lab was built. Run
`python lab/run_lab.py`; per-attack detection rates and benign false-positive rates are written to
`eval/results/lab_<run_id>.json`, and `python eval/report.py` adds them to [eval/RESULTS.md](eval/RESULTS.md).

### In-sample numbers (kept for reference, not evidence of detection)

| Metric | Value | Why it is in-sample |
|---|---|---|
| Accuracy | 97.5% | earlier runs of the original pipeline; the original README labelled them in-sample |
| F1-Score | 97.1% | same |
| False Positive Rate | 2.9% | same |
| Zero-Day Detection | 87.5% | same |
| `model_engine.py` persisted model | 100% accuracy, 4 classes | reads only the first 25,000 rows per CSV and applies SMOTE before the train/test split |

Reproduce: `python eval/cicids2017_eval.py` (~20 min, writes `eval/results/`), then `python eval/report.py`.

---

## Reverse-proxy mode

- Reverse proxy that intercepts every HTTP request; Active mode (block) and Passive mode (log only)
- Risk score 0-100 with ALLOW / FLAG / BLOCK decisions; signature boosts for SQL injection, XSS and command injection
- Hybrid models: Random Forest, a 3-detector Isolation Forest ensemble, AA-RF, a One-Class SVM zero-day
  detector, SHAP explanations
- **How a request is scored:** an HTTP request is not a flow, so the proxy picks a stored CIC-IDS2017 sample vector
  for the class suggested by the payload and the `X-Attack-Class` header, and runs the models on that. Proxy-mode
  scores therefore show the pipeline working, not measured detection; the measured numbers above come from flows.

### Cyber Range (HTTP simulator)

| Category | Attacks |
|---|---|
| Web Application | SQL Injection, XSS, Command Injection, XXE, SSRF, Path Traversal, Deserialization |
| Identity & Auth | Brute Force, Credential Stuffing, Session Hijacking, Token Replay |
| Malware Ops | Ransomware, C2 Beacon, Fileless Malware, DNS Tunneling (HTTP stand-in) |
| Network (HTTP) | HTTP GET Flood, plus HTTP stand-ins named SYN Flood, IP Spoofing, ARP Spoofing, MITM |

The network entries only send HTTP requests to the victim app and are labelled as stand-ins in the UI. Real
SYN floods, ARP poisoning and DNS tunnelling run in the network lab.

### Analytics dashboard
- Network Lab: live flow and rule detections from the lab sensor
- AA-RF hybrid architecture, Isolation Forest ensemble, zero-day statistics, SHAP feature importance
- Adversarial robustness curves (FGSM / PGD), ablation study, learning curves, feature ranking

---

## Tech stack

| Layer | Technology |
|---|---|
| ML | Python 3.11, scikit-learn, SHAP, NumPy, pandas |
| Services | Flask, Flask-CORS |
| Network lab | Docker Compose, tcpdump, CICFlowMeter v4 (Java), nmap, hping3, slowhttptest, hydra, dsniff |
| Frontend | Next.js, TypeScript, Tailwind CSS, Recharts |

---

## Installation

Requirements: Python 3.11+, Node.js 18+, the CIC-IDS2017 MachineLearningCVE CSVs, and Docker for the lab.

```powershell
cd backend
pip install -r requirements.txt
python start_all.py          # Brain :5000, Proxy :5001, Victim :6060

cd ../frontend
npm install
npm run dev                  # Dashboard :3000
```

The evaluation scripts read the CSVs from `D:\MachineLearningCSV\MachineLearningCVE` by default; pass
`--data <dir>` or set `CICIDS2017_DIR` to use another location.

Tests: `cd backend; python -m pytest tests` and `python -m pytest lab/sensor eval/tests`.

---

## Usage

**Network lab:** see above, or the **Network Lab** tab while `run_lab.py --keep-up` is running.

**Reverse proxy:** open `http://localhost:3000` -> **Cyber Range** -> pick an attack -> **Launch**. Toggle ACTIVE
mode (block when risk >= 60) in the Cyber Range header.

**Manual prediction:** **Manual Test** tab -> pick a preset -> **Predict** for the RF label, risk score and SHAP
explanation.

---

## Limitations

| Limitation | Detail |
|---|---|
| Unseen attack types | On held-out days the model flags 0.6%-17.1% of the attack flows it has no class for (table above). |
| Lab benign traffic is simple | The client browses, resolves names, downloads over FTP and runs SSH sessions; real networks are noisier, so lab false-positive rates are a lower bound. |
| Live view is segmented | The live sensor converts 15 s pcap segments, so long connections are split; the evaluation uses whole-run captures. |
| Proxy mode does not measure flows | See "How a request is scored" above. |
| Logs are in memory | Proxy and sensor logs reset on restart. |

---

## Project structure

```
idsm/
├── backend/
│   ├── proxy_service.py        # Proxy / IDS (:5001), Cyber Range, mounts the sensor API
│   ├── sensor_api.py           # /api/sensor/*: ingest CICFlowMeter CSVs + rule alerts, live detections
│   ├── flow_features.py        # CICFlowMeter v4 columns -> 78 CIC-IDS2017 features
│   ├── flow_detector.py        # flow scoring: scaler + RF + IsolationForest + ACG blend
│   ├── model_engine.py         # original training pipeline and predict_hybrid
│   ├── app.py, victim_app.py   # Brain (:5000), vulnerable victim app (:6060)
│   └── models/                 # trained models (git-ignored); models/flow/ from eval/train_flow_model.py
├── lab/
│   ├── docker-compose.yml      # victim, client, attacker, sensor, hubmode on one bridge
│   ├── attacker/ victim/ client/ sensor/
│   └── run_lab.py              # end-to-end lab run + evaluation
├── eval/
│   ├── cicids2017_eval.py      # random split + day hold-out
│   ├── train_flow_model.py     # deployable flow models
│   ├── lab_eval.py             # per-attack detection / false positives on a lab run
│   ├── report.py -> RESULTS.md
│   └── results/                # measured results (JSON)
└── frontend/app/components/    # NetworkLab.tsx, CyberRange.tsx, dashboards
```

---

## Academic context

**Institution:** BMS Institute of Technology & Management
**Department:** Information Science & Engineering
**Guide:** Sweta M S
**Team:** Atul Kumar Mishra · Arnab Paul · Ankit Singh · Devansh Agarwal
**Semester:** 5th (2024–25)
