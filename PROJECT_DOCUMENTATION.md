How to compute SHAP values in real-time (<100ms) without compromising detection throughput or accuracy?

**SP-5: Adversarial Robustness**  
How to ensure the IDS remains effective against adversarial attacks that deliberately craft network traffic to evade detection?

## 2.2 Problem Objectives

### Primary Objectives

**PO-1: Develop Novel Hybrid Architecture**  
Design and implement the Adaptive Anomaly-Guided Random Forest (AA-RF) algorithm that dynamically weights anomaly detection and supervised classification based on prediction confidence.

**Target Metric:** F1-Score ≥97%, statistically significant improvement over baseline RF (p<0.05)

**PO-2: Create Multi-Level Ensemble Anomaly Detector**  
Implement three feature-specialized Isolation Forests (Temporal, Statistical, Protocol) with weighted ensemble aggregation to reduce false positives.

**Target Metric:** ≥20% reduction in false positive rate vs. single Isolation Forest

**PO-3: Achieve High Zero-Day Detection Rate**  
Develop One-Class SVM-based zero-day detector with isotonic regression confidence calibration for novel attack identification.

**Target Metric:** ≥85% detection rate on previously unseen attack types, ECE <5%

**PO-4: Implement Real-Time Explainability**  
Integrate SHAP-based explainability framework that generates feature importance for every prediction without degrading inference speed.

**Target Metric:** SHAP computation <50ms per prediction, maintain >10K flows/sec throughput

**PO-5: Validate Adversarial Robustness**  
Evaluate system performance under FGSM and PGD adversarial attacks with network-constrained perturbations.

**Target Metric:** ≥85% accuracy under ε=0.1 FGSM attack after defensive training

### Secondary Objectives

**SO-1: Comprehensive Evaluation Framework**  
Create ablation studies, statistical significance tests, and computational complexity analysis to validate each component's contribution.

**SO-2: Interactive Web Dashboard**  
Develop real-time monitoring interface with Cyber Range attack simulation, 8-tab analytics dashboard, and manual testing suite.

**SO-3: Production-Ready Architecture**  
Design scalable microservice architecture with Flask-based ML engine and Next.js dashboard supporting >10K flows/sec.

**SO-4: Research Dissemination**  
Document all algorithms, experiments, and results in research-grade format suitable for academic publication.

---

# 3. REQUIREMENT ANALYSIS

## 3.1 Introduction

This chapter details the comprehensive requirements for the Sentinel IDS system, covering functional capabilities, performance benchmarks, software dependencies, hardware specifications, and system constraints. Requirements are categorized using the MoSCoW prioritization method (Must-have, Should-have, Could-have, Won't-have).

The requirements analysis is structured to support:
1. **Academic Research:** Rigorous validation and reproducibility
2. **Real-World Deployment:** Production-ready performance and scalability
3. **User Experience:** Intuitive interfaces for security analysts
4. **Maintainability:** Modular design and comprehensive documentation

## 3.2 Functional Requirements

### 3.2.1 Core Detection Capabilities

**FR-1: Real-Time Traffic Classification (MUST)**
- **Description:** System shall classify network flows as benign or malicious in real-time
- **Input:** 78-feature vector per network flow (CIC-IDS2017 standard)
- **Output:** Binary classification (Benign/Malicious) + Confidence score [0,1]
- **Performance:** <100ms inference latency per flow
- **Acceptance Criteria:** ≥97% accuracy on test set

**FR-2: Multi-Class Attack Type Identification (MUST)**
- **Description:** System shall identify specific attack categories for malicious traffic
- **Supported Categories:** DDoS, DoS Hulk, DoS GoldenEye, DoS Slowloris, Port Scan, FTP-Patator, SSH-Patator, Web Attack (Brute Force, SQL Injection, XSS), Infiltration, Bot, Heartbleed
- **Output:** Attack type label + Confidence distribution across 15 categories
- **Acceptance Criteria:** ≥95% F1-score for all attack types

**FR-3: Anomaly Score Generation (MUST)**
- **Description:** System shall generate anomaly scores from ensemble of 3 specialized Isolation Forests
- **Components:**
  - Temporal IF: Trained on 27 time-based features
  - Statistical IF: Trained on 22 statistical features
  - Protocol IF: Trained on 15 protocol features
- **Output:** Ensemble anomaly score $s_{iso} \in [0,1]$, individual scores $s_{iso}^{(k)}$
- **Acceptance Criteria:** Correlation with ground truth anomalies ≥0.85

**FR-4: Zero-Day Attack Detection (MUST)**
- **Description:** System shall detect novel attack patterns not present in training data
- **Method:** One-Class SVM trained exclusively on benign traffic
- **Output:** Zero-day flag + Calibrated confidence score
- **Acceptance Criteria:** ≥85% detection rate on held-out attack types

### 3.2.2 Explainability Features

**FR-5: SHAP Feature Importance (MUST)**
- **Description:** System shall generate SHAP values for every prediction
- **Output:** Feature importance scores $\phi_j(x)$ for all 78 features
- **Visualization:** Bar charts showing top-10 contributing features
- **Acceptance Criteria:** SHAP computation <50ms per prediction

**FR-6: Attack Signature Extraction (SHOULD)**
- **Description:** System shall extract human-readable attack signatures from decision tree paths
- **Output:** Rule-based signature (e.g., "IF Flow_Duration>300 AND Fwd_Packets<5 THEN Port_Scan")
- **Format:** JSON export of decision rules
- **Acceptance Criteria:** ≥80% of predictions have extractable signatures

**FR-7: Counterfactual Generation (COULD)**
- **Description:** System shall generate "what-if" scenarios showing minimal changes to make benign
- **Output:** Modified feature vector $x'$ such that prediction flips to benign
- **Constraint:** Minimize $||x - x'||_2$ subject to $D(x') = \text{benign}$
- **Acceptance Criteria:** Counterfactual found for ≥70% of malicious samples

### 3.2.3 Live Monitoring and Simulation

**FR-8: Real-Time Packet Capture (SHOULD)**
- **Description:** System shall capture live network traffic and extract CIC-IDS2017 features
- **Dependencies:** Scapy (Python), Npcap (Windows) or libpcap (Linux)
- **Features Extracted:** All 78 CIC-IDS2017 features from raw packets
- **Performance:** ≥5,000 packets/sec processing rate
- **Acceptance Criteria:** Feature extraction accuracy ≥98% vs. ground truth

**FR-9: Cyber Range Attack Simulation (MUST)**
- **Description:** System shall simulate 15+ attack categories using pre-extracted feature vectors
- **Attack Library:** 100 samples per attack type from CIC-IDS2017 dataset
- **Functionality:** 
  - Category-based attack selection
  - Real-time inference stream
  - Detection result visualization
- **Acceptance Criteria:** All 15 attack types detectable with ≥90% accuracy

**FR-10: Manual Traffic Pattern Builder (SHOULD)**
- **Description:** Users shall create custom traffic patterns for testing
- **Interface:** Form-based input for all 78 features with validation
- **Presets:** Quick-test buttons for common attack signatures
- **Export:** Save/load custom test cases as JSON
- **Acceptance Criteria:** UI supports all 78 features with type validation

### 3.2.4 Analytics and Reporting

**FR-11: Multi-Tab Analytics Dashboard (MUST)**
- **Description:** System shall provide 8 specialized analytics tabs
- **Tabs:**
  1. AA-RF Analysis: Hybrid algorithm breakdown
  2. Ensemble IF: 3-model contribution charts
  3. Zero-Day Detection: Novelty detection statistics
  4. XAI Explainability: SHAP importance visualizations
  5. Adversarial Robustness: Attack curves (FGSM/PGD)
  6. Model Comparison: Ablation study results
  7. Performance Metrics: Learning curves, cross-validation
  8. Feature Importance: Top-N feature rankings
- **Update Frequency:** Real-time WebSocket updates for live metrics
- **Acceptance Criteria:** All tabs load <2 seconds, responsive design

**FR-12: Validation Suite (SHOULD)**
- **Description:** System shall support batch testing across attack categories
- **Functionality:**
  - Run comprehensive test suites (1000+ samples)
  - Generate confusion matrices per attack type
  - Export results as CSV/JSON
  - Statistical significance tests (McNemar, paired t-test)
- **Acceptance Criteria:** Batch processing ≥1,000 flows/sec

### 3.2.5 Active Learning and Model Updates

**FR-13: Active Learning Queue (COULD)**
- **Description:** System shall queue uncertain predictions for expert labeling
- **Trigger:** Predictions with entropy $H > 0.8$ or anomaly score $s_{iso} > 0.7$
- **Queue Management:** FIFO with max 1000 entries
- **Acceptance Criteria:** ≥50% of queued samples truly ambiguous

**FR-14: Model Retraining (COULD)**
- **Description:** System shall support online model updates with new labeled data
- **Functionality:**
  - Incremental training with new samples
  - Model versioning (v1, v2, ...)
  - Rollback to previous version
- **Acceptance Criteria:** Retraining completes <30 minutes for 10K new samples

## 3.3 Non-Functional Requirements

### 3.3.1 Performance Requirements

**NFR-1: Inference Latency (MUST)**
- **Requirement:** <100ms per network flow (end-to-end)
- **Breakdown:**
  - Feature extraction: <30ms
  - Ensemble IF scoring: <20ms
  - AA-RF classification: <30ms
  - SHAP computation: <20ms
- **Measurement:** 95th percentile latency under load

**NFR-2: Throughput (MUST)**
- **Requirement:** ≥10,000 network flows/second
- **Scalability:** Linear scaling with CPU cores
- **Stress Test:** Maintain throughput for 24-hour continuous operation
- **Acceptance Criteria:** <5% throughput degradation after 24 hours

**NFR-3: Model Accuracy (MUST)**
- **Overall Accuracy:** ≥97.5%
- **Per-Class F1-Score:** ≥95% for all 15 attack types
- **False Positive Rate:** ≤3%
- **False Negative Rate:** ≤2.5%
- **Zero-Day Detection:** ≥85%

**NFR-4: Memory Footprint (SHOULD)**
- **Model Size:** <500MB for all models combined
- **Runtime Memory:** <2GB RAM during inference
- **Disk Storage:** <10GB for models + training data
- **Acceptance Criteria:** Deployable on 8GB RAM systems

### 3.3.2 Scalability Requirements

**NFR-5: Horizontal Scalability (COULD)**
- **Requirement:** Support distributed deployment across multiple nodes
- **Load Balancing:** Round-robin or least-connections algorithm
- **Synchronization:** Shared model state via Redis/MongoDB
- **Target:** 10x throughput increase with 10 nodes

**NFR-6: Feature Scaling (SHOULD)**
- **Requirement:** Support additional features beyond 78 CIC-IDS2017 features
- **Maximum:** Up to 150 features without architecture changes
- **Dynamic Feature Selection:** Automatically select top-N most important features
- **Acceptance Criteria:** Performance maintained with +50% feature increase

### 3.3.3 Reliability and Availability

**NFR-7: System Uptime (MUST)**
- **Requirement:** 99.9% availability (≤8.76 hours downtime/year)
- **Fault Tolerance:** Automatic recovery from service crashes
- **Health Checks:** Heartbeat monitoring every 30 seconds
- **Acceptance Criteria:** <10 seconds recovery time after failure

**NFR-8: Data Integrity (MUST)**
- **Requirement:** Zero data loss during processing
- **Validation:** Feature vector checksums before inference
- **Logging:** Comprehensive audit trail for all predictions
- **Acceptance Criteria:** 100% traceability for predictions

### 3.3.4 Security Requirements

**NFR-9: Model Adversarial Robustness (MUST)**
- **FGSM Attack:** ≥85% accuracy under ε=0.1 perturbation
- **PGD Attack:** ≥80% accuracy under ε=0.1, 10 iterations
- **Network Constraints:** Perturbations respect protocol semantics (e.g., TCP flags are binary)
- **Acceptance Criteria:** <15% accuracy drop under adversarial conditions

**NFR-10: API Authentication (SHOULD)**
- **Requirement:** JWT-based authentication for REST API endpoints
- **Token Expiry:** 24-hour session timeout
- **Rate Limiting:** 1000 requests/minute per user
- **Acceptance Criteria:** Unauthorized access blocked with 401 status

### 3.3.5 Usability Requirements

**NFR-11: Dashboard Responsiveness (MUST)**
- **Requirement:** UI remains responsive under heavy load
- **Max Render Time:** <2 seconds for any dashboard tab
- **WebSocket Latency:** <500ms for live updates
- **Acceptance Criteria:** 60 FPS during animations

**NFR-12: Documentation Completeness (MUST)**
- **Code Documentation:** 100% function/class docstrings
- **API Documentation:** OpenAPI/Swagger specification
- **User Guide:** Step-by-step tutorials with screenshots
- **Acceptance Criteria:** New users can run first attack simulation <15 minutes

### 3.3.6 Maintainability Requirements

**NFR-13: Code Modularity (MUST)**
- **Requirement:** Loosely coupled modules with clean interfaces
- **Metrics:**
  - Cyclomatic complexity <10 per function
  - Module cohesion >0.7
  - Coupling factor <0.3
- **Acceptance Criteria:** Individual components replaceable without affecting others

**NFR-14: Test Coverage (SHOULD)**
- **Unit Tests:** ≥80% code coverage
- **Integration Tests:** All API endpoints covered
- **End-to-End Tests:** Critical user flows automated
- **Acceptance Criteria:** CI/CD pipeline passes all tests

## 3.4 Software Requirements

### 3.4.1 Backend (ML Engine)

**Backend Technology Stack:**

|Component|Technology|Version|Purpose|
|---------|----------|-------|-------|
|**Core Language**|Python|3.11+|ML model implementation|
|**ML Framework**|scikit-learn|1.3+|RF, IF, One-Class SVM|
|**Explainability**|SHAP|0.42+|Feature importance|
|**Numerical Computing**|NumPy|1.24+|Matrix operations|
|**Data Processing**|Pandas|2.0+|DataFrame operations|
|**API Framework**|Flask|2.3+|REST API server|
|**Packet Capture**|Scapy|2.5+|Live network sniffing|
|**Validation**|pytest|7.4+|Unit testing|

**Python Dependencies (`requirements.txt`):**
```
scikit-learn==1.3.0
shap==0.42.1
numpy==1.24.3
pandas==2.0.3
flask==2.3.2
flask-cors==4.0.0
scapy==2.5.0
joblib==1.3.1
pytest==7.4.0
```

### 3.4.2 Frontend (Web Dashboard)

**Frontend Technology Stack:**

|Component|Technology|Version|Purpose|
|---------|----------|-------|-------|
|**Framework**|Next.js|14+|React-based SSR framework|
|**Language**|TypeScript|5+|Type-safe JavaScript|
|**Styling**|Tailwind CSS|3.3+|Utility-first CSS|
|**Charts**|Recharts|2.7+|Data visualization|
|**HTTP Client**|Axios|1.4+|API communication|
|**State Management**|React Hooks|18+|Component state|
|**Build Tool**|Webpack|5+|(bundled with Next.js)|

**Dependencies (`package.json`):**
```json
{
  "dependencies": {
    "next": "14.0.0",
    "react": "18.2.0",
    "react-dom": "18.2.0",
    "typescript": "5.2.2",
    "tailwindcss": "3.3.3",
    "recharts": "2.7.2",
    "axios": "1.4.0"
  }
}
```

### 3.4.3 Operating System Requirements

**Supported Operating Systems:**
- **Primary:** Windows 10/11 (64-bit)
- **Secondary:** Ubuntu 20.04/22.04 LTS
- **macOS:** 12 (Monterey) or later

**OS-Specific Requirements:**
- **Windows:** Npcap driver for packet capture
- **Linux:** libpcap-dev, sudo privileges for raw socket access
- **macOS:** libpcap (pre-installed), admin access for packet capture

### 3.4.4 Development Tools

**Required Development Tools:**
- **IDE:** Visual Studio Code, PyCharm, or equivalent
- **Version Control:** Git 2.30+
- **Package Managers:** pip (Python), npm/yarn (Node.js)
- **Container (Optional):** Docker 20+, docker-compose 1.29+

## 3.5 Hardware Requirements

### 3.5.1 Minimum Requirements

**Development Environment:**
- **Processor:** Intel i5 8th Gen or AMD Ryzen 5 (4 cores, 8 threads)
- **RAM:** 8GB DDR4
- **Storage:** 50GB available SSD space
- **Network:** 100 Mbps Ethernet or Wi-Fi
- **GPU:** Not required (CPU-only inference)

**Expected Performance:**
- Inference throughput: ~3,000 flows/sec
- Model training time: ~45 minutes (full dataset)
- Dashboard responsiveness: Acceptable for testing

### 3.5.2 Recommended Requirements

**Production Deployment:**
- **Processor:** Intel i7 11th Gen or AMD Ryzen 7 (8 cores, 16 threads)
- **RAM:** 16GB DDR4/DDR5
- **Storage:** 100GB NVMe SSD
- **Network:** 1 Gbps Ethernet (dedicated NIC for packet capture)
- **GPU:** Optional: NVIDIA GTX 1660 or RTX 3060 (for future deep learning models)

**Expected Performance:**
- Inference throughput: ~12,000 flows/sec
- Model training time: ~20 minutes (full dataset)
- Dashboard responsiveness: Smooth 60 FPS

### 3.5.3 Optimal Requirements

**Research and High-Throughput Scenarios:**
- **Processor:** Intel i9 12th Gen or AMD Ryzen 9 (12+ cores, 24+ threads)
- **RAM:** 32GB DDR5
- **Storage:** 256GB NVMe SSD
- **Network:** 10 Gbps Ethernet with hardware offloading
- **GPU:** NVIDIA RTX 3080 or later (for adversarial training, SHAP acceleration)

**Expected Performance:**
- Inference throughput: ~20,000+ flows/sec
- Model training time: ~10 minutes (full dataset)
- Support for distributed deployment

## 3.6 System Constraints

### 3.6.1 Technical Constraints

**TC-1: Dataset Dependency**
- **Constraint:** System is trained on CIC-IDS2017 dataset (2017 network traffic)
- **Impact:** May require retraining for modern network environments (2024+)
- **Mitigation:** Active learning for continuous adaptation

**TC-2: Feature Extraction Overhead**
- **Constraint:** 78-feature extraction requires full flow assembly (bidirectional packets)
- **Impact:** Cannot process live traffic at wire-speed >10Gbps
- **Mitigation:** Hardware acceleration, flow sampling

**TC-3: Scapy Performance Limitations**
- **Constraint:** Scapy (Python) is slower than C-based packet capture tools
- **Impact:** Packet loss under high traffic load (>50,000 packets/sec)
- **Mitigation:** Use multiprocessing, consider Scapy substitutes (Pyshark, dpkt)

### 3.6.2 Operational Constraints

**OC-1: Administrative Privileges**
- **Constraint:** Live packet capture requires root/admin access
- **Impact:** Deployment restricted to trusted environments
- **Mitigation:** Pre-extracted features for demo/testing scenarios

**OC-2: Network Interface Promiscuous Mode**
- **Constraint:** Packet capture requires promiscuous mode on network interface
- **Impact:** May violate corporate network policies
- **Mitigation:** Use SPAN/mirror ports for non-intrusive monitoring

**OC-3: Continuous Data Availability**
- **Constraint:** Model accuracy depends on representative training data
- **Impact:** Performance degrades on network environments dissimilar to CIC-IDS2017
- **Mitigation:** Cross-dataset validation, transfer learning

### 3.6.3 Resource Constraints

**RC-1: Memory for Large-Scale Inference**
- **Constraint:** Batch inference on millions of flows requires significant RAM
- **Impact:** Cannot process entire CIC-IDS2017 dataset (2.8M flows) in-memory on 8GB systems
- **Mitigation:** Streaming inference, mini-batch processing

**RC-2: Model Persistence Size**
- **Constraint:** Random Forest with 100 trees and Isolation Forests total ~300MB
- **Impact:** Slower model loading (5-10 seconds on HDD)
- **Mitigation:** SSD storage, model compression (pruning)

### 3.6.4 Research Constraints

**RC-1: Limited Real-World Validation**
- **Constraint:** System validated only on academic datasets (CIC-IDS2017)
- **Impact:** Unknown performance on proprietary enterprise networks
- **Mitigation:** Request industry partnerships for real-world data

**RC-2: Simulated Attack Traffic**
- **Constraint:** CIC-IDS2017 attacks are lab-generated, not real-world attacks
- **Impact:** May not generalize to sophisticated APTs
- **Mitigation:** Incorporate honeypot data, CTI (Cyber Threat Intelligence) feeds

## 3.7 Assumptions

### 3.7.1 Data Assumptions

**DA-1: Bidirectional Flow Availability**
- **Assumption:** Network traffic can be assembled into bidirectional flows (forward + backward packets)
- **Justification:** CIC-IDS2017 features require flow-level statistics
- **Validity:** True for most modern network monitoring tools

**DA-2: Flow Duration Determinability**
- **Assumption:** Flows have determinable start/end times (via TCP handshake/FIN or timeout)
- **Justification:** Flow Duration is a critical feature
- **Validity:** True for TCP flows; approximated for UDP via timeouts

**DA-3: Feature Extraction Accuracy**
- **Assumption:** CIC-IDS2017 features are extractable with ≥98% accuracy from raw packets
- **Justification:** Ground truth comparison in Sharafaldin et al. (2018)
- **Validity:** Validated via demo_live_extraction.py

### 3.7.2 Model Assumptions

**MA-1: Training Data Representativeness**
- **Assumption:** CIC-IDS2017 training set is representative of real-world network traffic
- **Justification:** Dataset contains 5 days of diverse attacks from UNB network
- **Validity:** Partially true; may not cover all modern attack vectors (e.g., IoT botnets, cryptojacking)

**MA-2: Attack Independence**
- **Assumption:** Network flows are independent and identically distributed (i.i.d.)
- **Justification:** Required for statistical learning theory
- **Validity:** Often violated in real-world (temporal dependencies, coordinated attacks)

**MA-3: Feature Importance Stability**
- **Assumption:** Top-10 features identified by SHAP remain stable across attack types
- **Justification:** Enables consistent attack signature extraction
- **Validity:** Empirically validated via XAI experiments

### 3.7.3 Operational Assumptions

**OA-1: Network Traffic Availability**
- **Assumption:** System has access to network traffic (via SPAN port, inline deployment, or host-based monitoring)
- **Justification:** Required for real-time detection
- **Validity:** True for enterprise networks with proper access controls

**OA-2: Low Latency Network**
- **Assumption:** Network latency between monitored endpoints and IDS <10ms
- **Justification:** Ensures timely detection and response
- **Validity:** True for LAN environments; may not hold for WAN deployments

**OA-3: Expert Availability for Active Learning**
- **Assumption:** Security analysts available to label queued uncertain predictions
- **Justification:** Required for active learning module (FR-13)
- **Validity:** Depends on operational staffing; may use crowd-sourcing alternatives

### 3.7.4 Threat Model Assumptions

**TA-1: Attacker Knowledge**
- **Assumption:** Attackers have limited knowledge of IDS internals (non-white-box)
- **Justification:** Adversarial robustness evaluation assumes black-box or gray-box attackers
- **Validity:** Conservative; white-box attacks (model inversion) out of scope

**TA-2: Adversarial Budget**
- **Assumption:** Attackers can perturb features by ≤10% (ε=0.1) without detection by other means
- **Justification:** Larger perturbations violate network protocol constraints
- **Validity:** Empirically validated via constrained adversarial examples

**TA-3: No Payload Obfuscation**
- **Assumption:** Attackers do not encrypt or obfuscate payload beyond standard protocols
- **Justification:** CIC-IDS2017 features are flow-based, not payload-based
- **Validity:** True for non-encrypted attacks; modern encrypted attacks (TLS 1.3) may evade detection

---

# 4. SYSTEM DESIGN

## 4.1 Introduction

This chapter presents the comprehensive system design for Sentinel IDS, detailing the architectural decisions, component interactions, data flows, and design trade-offs. The design follows a **layered microservice architecture** with clear separation between:
1. **Data Layer:** Packet capture and feature extraction
2. **Model Layer:** ML inference engine (AA-RF, Ensemble IF, Zero-Day Detector)
3. **Service Layer:** REST API and WebSocket servers
4. **Presentation Layer:** Next.js web dashboard

The design prioritizes:
- **Modularity:** Each component is independently deployable and testable
- **Scalability:** Horizontal scaling through stateless services
- **Maintainability:** Clean interfaces and comprehensive documentation
- **Performance:** Sub-100ms inference latency, >10K flows/sec throughput

## 4.2 Design Objectives

### 4.2.1 Primary Design Goals

**DG-1: Research-Grade Algorithm Implementation**
- **Objective:** Faithfully implement AA-RF, Ensemble IF, Zero-Day Detector, and XAI modules as described in research literature
- **Success Criteria:** Reproduce published results (97.5% accuracy, 87.5% zero-day detection)
- **Design Decision:** Pure Python implementation for transparency and reproducibility

**DG-2: Real-Time Inference Performance**
- **Objective:** Achieve <100ms end-to-end latency and >10K flows/sec throughput
- **Success Criteria:** 95th percentile latency <100ms under load testing
- **Design Decision:** 
  - Precompiled models (joblib serialization)
  - Vectorized NumPy operations
  - Multiprocessing for parallel inference

**DG-3: Web-Based User Interface**
- **Objective:** Provide comprehensive monitoring and testing tools accessible via web browser
- **Success Criteria:** Zero installation for end-users (except Python/Node.js for developers)
- **Design Decision:** Next.js SPA (Single Page Application) with REST API backend

**DG-4: Explainability First**
- **Objective:** Every prediction includes SHAP-based feature importance
- **Success Criteria:** SHAP computation <50ms per prediction
- **Design Decision:** TreeSHAP algorithm (optimized for tree-based models)

### 4.2.2 Secondary Design Goals

**DG-5: Extensibility for Future Research**
- **Objective:** Easy integration of new models (e.g., deep learning, graph neural networks)
- **Design Decision:** Plugin architecture for model registration

**DG-6: Cross-Platform Compatibility**
- **Objective:** Run on Windows, Linux, macOS without code changes
- **Design Decision:** Platform-agnostic Python/JavaScript stack

**DG-7: Minimal External Dependencies**
- **Objective:** Reduce supply chain vulnerabilities and deployment complexity
- **Design Decision:** Only well-established libraries (scikit-learn, React, Flask)

## 4.3 Overall System Architecture

### 4.3.1 High-Level Architecture Diagram

```plantuml
@startuml SentinelIDS_Architecture

!define RECTANGLE class

skinparam backgroundColor #FEFEFE
skinparam rectangle {
    BackgroundColor<<layer1>> #E3F2FD
    BackgroundColor<<layer2>> #FFF3E0
    BackgroundColor<<layer3>> #E8F5E9
    BackgroundColor<<layer4>> #F3E5F5
    BorderColor #424242
    FontSize 12
}

title Sentinel IDS - Overall System Architecture

rectangle "**PRESENTATION LAYER**" <<layer4>> {
    rectangle "Next.js Web Dashboard" as Dashboard {
        rectangle "Cyber Range\nUI" as CyberRange
        rectangle "Analytics\nDashboard" as Analytics
        rectangle "Manual Test\nUI" as ManualTest
    }
}

rectangle "**SERVICE LAYER**" <<layer3>> {
    rectangle "Proxy Service\n(Flask:5001)" as Proxy {
        rectangle "REST API\nEndpoints" as REST
        rectangle "WebSocket\nServer" as WebSocket
    }
    rectangle "Brain Service\n(Flask:5000)" as Brain {
        rectangle "Inference\nEngine" as Inference
        rectangle "Model\nLoader" as ModelLoader
    }
}

rectangle "**MODEL LAYER**" <<layer2>> {
    rectangle "AA-RF Module" as AARF {
        rectangle "Random Forest\nClassifier" as RF
        rectangle "Adaptive\nWeighting" as AdaptiveW
    }
    rectangle "Ensemble IF Module" as EnsIF {
        rectangle "Temporal IF" as TempIF
        rectangle "Statistical IF" as StatIF
        rectangle "Protocol IF" as ProtoIF
    }
    rectangle "Zero-Day\nDetector" as ZeroDay {
        rectangle "One-Class\nSVM" as OCSVM
        rectangle "Isotonic\nCalibration" as Calibration
    }
    rectangle "XAI Explainer" as XAI {
        rectangle "SHAP\nExplainer" as SHAP
        rectangle "Attack\nSignatures" as Signatures
    }
}

rectangle "**DATA LAYER**" <<layer1>> {
    rectangle "Feature Extractor" as FeatureExt {
        rectangle "CIC-IDS2017\n78 Features" as Features
    }
    rectangle "Packet Capture" as PacketCap {
        rectangle "Scapy\nSniffer" as Scapy
    }
    rectangle "Dataset Loader" as DataLoader {
        rectangle "CIC-IDS2017\nCSV Files" as Dataset
    }
}

' Connections
Dashboard --> Proxy : HTTP/WebSocket
Proxy --> Brain : HTTP (Internal)
Brain --> Inference
Inference --> AARF
Inference --> EnsIF
Inference --> ZeroDay
Inference --> XAI
AARF --> RF
AARF --> AdaptiveW
EnsIF --> TempIF
EnsIF --> StatIF
EnsIF --> ProtoIF
ZeroDay --> OCSVM
ZeroDay --> Calibration
XAI --> SHAP
Inference --> FeatureExt
FeatureExt --> Features
PacketCap --> Scapy
Scapy --> FeatureExt
DataLoader --> Dataset
Dataset --> Inference

@enduml
```

### 4.3.2 Layered Architecture Description

**Layer 1: Data Layer**
- **Purpose:** Acquire network traffic and transform into feature vectors
- **Components:**
  - **Packet Capture Module:** Scapy-based packet sniffing
  - **Feature Extractor:** Computes 78 CIC-IDS2017 features from raw packets
  - **Dataset Loader:** Loads pre-extracted features from CSV files
- **Interfaces:**
  - Input: Raw network packets (pcap), CSV files
  - Output: 78-dimensional feature vectors $x \in \mathbb{R}^{78}$

**Layer 2: Model Layer**
- **Purpose:** ML inference and prediction generation
- **Components:**
  - **AA-RF Module:** Hybrid anomaly-guided random forest
  - **Ensemble IF Module:** 3 specialized isolation forests
  - **Zero-Day Detector:** One-Class SVM with calibration
  - **XAI Explainer:** SHAP-based feature attribution
- **Interfaces:**
  - Input: Feature vector $x$
  - Output: Prediction $\hat{y}$, confidence $p$, SHAP values $\phi$

**Layer 3: Service Layer**
- **Purpose:** Expose ML models via REST API and manage client connections
- **Components:**
  - **Brain Service (Port 5000):** Core ML inference engine
  - **Proxy Service (Port 5001):** API gateway and load balancer
- **Interfaces:**
  - REST API: `/predict`, `/batch-predict`, `/analytics`, `/status`
  - WebSocket: Live updates for Cyber Range

**Layer 4: Presentation Layer**
- **Purpose:** User-facing web dashboard
- **Components:**
  - **Cyber Range:** Attack simulation interface
  - **Analytics Dashboard:** 8-tab research metrics visualization
  - **Manual Test:** Custom traffic pattern builder
- **Technologies:** Next.js 14, React 18, Tailwind CSS, Recharts

### 4.3.3 Component Interaction Flow

```plantuml
@startuml ComponentInteraction

actor User
participant "Web Dashboard" as Web
participant "Proxy Service" as Proxy
participant "Brain Service" as Brain
participant "AA-RF Model" as AARF
participant "Ensemble IF" as EnsIF
participant "XAI Explainer" as XAI
database "Model Storage" as Storage

User -> Web: Launch Attack (Cyber Range)
activate Web
Web -> Proxy: POST /cyber-range/launch
activate Proxy
Proxy -> Brain: POST /predict {features: [78 values]}
activate Brain

Brain -> EnsIF: compute_anomaly_score(x)
activate EnsIF
EnsIF --> Brain: s_iso = 0.85
deactivate EnsIF

Brain -> AARF: predict(x, s_iso)
activate AARF
AARF --> Brain: y_pred="Malicious", p=0.97
deactivate AARF

Brain -> XAI: explain(x, y_pred)
activate XAI
XAI --> Brain: shap_values=[φ1, φ2, ..., φ78]
deactivate XAI

Brain --> Proxy: {prediction:"Malicious", confidence:0.97, shap:[...]}
deactivate Brain

Proxy --> Web: Return JSON response
deactivate Proxy

Web -> User: Display Detection Result + SHAP Chart
deactivate Web

@enduml
```

### 4.3.4 Deployment Architecture

```plantuml
@startuml DeploymentArchitecture

node "Development Machine" {
    node "Backend (localhost:5000)" {
        component "brain_service.py"
        component "model_engine.py"
        folder "models/" {
            artifact "aa_rf_model.pkl"
            artifact "ensemble_if.pkl"
            artifact "zero_day_detector.pkl"
        }
    }
    
    node "Proxy (localhost:5001)" {
        component "proxy_service.py"
    }
    
    node "Frontend (localhost:3000)" {
        component "Next.js Server"
        folder "React Components" {
            artifact "CyberRange.tsx"
            artifact "Analytics.tsx"
        }
    }
}

cloud "Network Traffic Source" {
    component "Live Packets\n(Scapy)"
    database "CIC-IDS2017\nDataset"
}

actor "Security Analyst\n(Web Browser)"

"Security Analyst\n(Web Browser)" --> "Next.js Server" : HTTP/WebSocket
"Next.js Server" --> "proxy_service.py" : API Calls
"proxy_service.py" --> "brain_service.py" : ML Inference
"brain_service.py" --> "models/" : Load Models
"Live Packets\n(Scapy)" --> "brain_service.py" : Feature Vectors
"CIC-IDS2017\nDataset" --> "brain_service.py" : Batch Testing

@enduml
```

## 4.4 Data Flow Design

### 4.4.1 Feature Extraction Data Flow

```plantuml
@startuml FeatureExtractionFlow

start

:Raw Network\nPackets;

partition "Packet Processing" {
    :Capture Packets\nvia Scapy;
    :Extract 5-tuple\n(src_ip, dst_ip, src_port, dst_port, protocol);
    :Group into\nBidirectional Flows;
}

partition "Feature Computation (78 Features)" {
    fork
        :Temporal Features (27)\n- Flow Duration\n- IAT Mean/Std/Max/Min\n- Active/Idle Times;
    fork again
        :Statistical Features (22)\n- Packet Counts\n- Packet Length Stats\n- Byte Counts;
    fork again
        :Protocol Features (15)\n- TCP Flags\n- Header Lengths\n- Window Sizes;
    end fork
    
    :Combine into\n78-dim Vector **x**;
}

partition "Preprocessing" {
    :Min-Max Scaling\nto [0,1] range;
    
    note right
        Scaler fit during training
        Applied during inference
    end note
}

:Feature Vector\n**x ∈ ℝ⁷⁸**;

stop

@enduml
```

### 4.4.2 Inference Pipeline Data Flow

```plantuml
@startuml InferencePipelineFlow

start

:Feature Vector\n**x ∈ ℝ⁷⁸**;

partition "Ensemble Isolation Forest" {
    fork
        :Temporal IF\n(27 features);
        :Score₁;
    fork again
        :Statistical IF\n(22 features);
        :Score₂;
    fork again
        :Protocol IF\n(15 features);
        :Score₃;
    end fork
    
    :Weighted Ensemble\n**s_iso = Σ wₖ·Scoreₖ**;
}

partition "AA-RF Classification" {
    :Random Forest\nPrediction;
    :P(malicious|x) = p_rf;
    
    :Compute Shannon\nEntropy H;
    
    :Adaptive Weighting\n**W(s_iso, H) = σ(α·s_iso + β·H + γ)**;
    
    :Final Decision\n**D(x) = W·p_rf + (1-W)·g(s_iso)**;
    
    if (D(x) > 0.5?) then (yes)
        :Classify as\n**MALICIOUS**;
    else (no)
        :Classify as\n**BENIGN**;
    endif
}

partition "Zero-Day Detection" {
    if (s_iso > threshold?) then (yes)
        :One-Class SVM\nDecision;
        
        if (Novelty Detected?) then (yes)
            :Flag as\n**ZERO-DAY**;
        else (no)
            :Normal Anomaly;
        endif
    else (no)
        :Skip Zero-Day Check;
    endif
}

partition "Explainability" {
    :Compute SHAP Values\n**φ = [φ₁, φ₂, ..., φ₇₈]**;
    
    :Extract Decision\nTree Paths;
    
    :Generate Attack\nSignature;
}

:Return Prediction\n{label, confidence, shap, signature};

stop

@enduml
```

### 4.4.3 Training Pipeline Data Flow

```plantuml
@startuml TrainingPipelineFlow

start

:CIC-IDS2017 Dataset\n(2.8M network flows);

partition "Data Preprocessing" {
    :Load CSV Files;
    
    :Handle Missing Values\n(forward fill);
    
    :Remove Infinite Values;
    
    :Balance Classes\n(SMOTE for minority attacks);
    
    :Train/Test Split\n(80/20, stratified);
}

partition "Feature Engineering" {
    :Fit Min-Max Scaler\non Training Set;
    
    :Scale Features\nto [0,1] range;
    
    :Feature Selection\n(top 78 features);
}

partition "Model Training" {
    fork
        partition "Ensemble IF" {
            :Train Temporal IF\n(27 features);
            :Train Statistical IF\n(22 features);
            :Train Protocol IF\n(15 features);
            :Optimize Weights\nvia Grid Search;
        }
    fork again
        partition "Random Forest" {
            :Train RF Classifier\n(100 trees, max_depth=20);
            :Hyperparameter Tuning\n(GridSearchCV);
        }
    fork again
        partition "Zero-Day Detector" {
            :Train One-Class SVM\n(benign samples only);
            :Fit Isotonic Calibration\n(on validation set);
        }
    end fork
    
    :Combine into
