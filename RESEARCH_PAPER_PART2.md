# SENTINEL IDS RESEARCH PAPER - PART 2

**Continued from Part 1**

---

# CHAPTER 3: REQUIREMENT ANALYSIS

## 3.1 Introduction

This chapter provides a thorough analysis of the operational and non-operational demands of the Sentinel Intrusion Detection System. The requirements were arranged systematically by categorization according to MoSCoW prioritization, which places each requirement as Must-have, Should-have, Could-have, or Won't-have. This arrangement allows focus on developing the requirements that provide essential capabilities while allowing for alternative enhancement options. The requirements were developed based on analysis of research objectives, technical limitations, security criteria, and implementation constraints within the overall project scope.

## 3.2 Functional Requirements

Functional requirements specify the behavior, features, and capabilities that the system must display to achieve its intended functions as an intelligent intrusion detection system. These requirements specify what the system must do without dictating implementation details.

### Core Detection Requirements

**FR-1: Real-Time Binary Classification (MUST)**
- **Input:** 78-dimensional feature vector from CIC-IDS2017 dataset
- **Output:** Binary classification (benign/malicious) + confidence score
- **Latency:** <100ms per flow
- **Accuracy:** ≥97% overall classification accuracy
- **Description:** The system must perform real-time classification of network traffic. Each network flow should be represented by 78 features and assigned a classification decision with confidence score within 100ms to minimize impact on network performance.

**FR-2: Multi-Class Attack Identification (MUST)**
- **Categories:** 15 attack types (DDoS, Web Attacks, Infiltration, Port Scan, Botnet, etc.)
- **Output:** Attack label + probability distribution for each attack type
- **F1-score:** ≥95% per-class performance despite class imbalance
- **Description:** Beyond binary classification, the system must identify the specific attack type from among 15 discrete attack categories found in CIC-IDS2017. For each detected malicious flow, display corresponding attack label with probability distribution.

**FR-3: Multi-Level Anomaly Detection (MUST)**
- **Architecture:** Three specialized Isolation Forest models
  1. **Temporal IF:** 27 temporal features (flow duration, IAT statistics, time patterns)
  2. **Statistical IF:** 22 statistical features (packet distributions, counts, ratios)
  3. **Protocol IF:** 15 protocol features (port numbers, headers, flow IDs)
- **Output:** Ensemble anomaly score s_iso ∈ [0,1]
- **Correlation:** ≥0.85 with ground truth attack scores
- **Description:** Each Isolation Forest generates an anomaly score, combined using weighted ensemble method to yield overall isolation score providing meaningful input to classification layer.

**FR-4: Zero-Day Attack Detection (MUST)**
- **Algorithm:** One-Class SVM trained exclusively on benign traffic
- **Detection Rate:** ≥85% for novel attacks not in training set
- **Description:** System must identify never-before-seen attacks by creating a decision boundary representing normal network traffic. Flows falling outside this boundary are flagged as potential zero-day threats, demonstrating generalization to attack types not included in known signatures.

### Explainability Requirements

**FR-5: SHAP Feature Attribution (MUST)**
- **Scope:** All 78 CIC-IDS2017 features
- **Computation:** <50ms per instance
- **Implementation:** TreeSHAP optimization for ensemble methods
- **Description:** Calculate SHAP values for all features for every detection decision, quantifying the degree of influence each feature has on classification outcome. Provides security analysts with theoretical basis for understanding detection reasoning and investigating false positives.

**FR-6: Attack Signature Extraction (SHOULD)**
- **Method:** Decision tree path extraction from Random Forest
- **Coverage:** ≥80% of correctly identified attacks
- **Description:** Extract interpretable attack signatures by examining paths taken by decision trees. For every detected attack, specify the precise sequence of feature-based decisions made to arrive at final classification, enabling threat intelligence analysis.

### Monitoring and Simulation Requirements

**FR-7: Live Packet Capture (SHOULD)**
- **Library:** Scapy packet manipulation
- **Rate:** ≥5,000 packets/second
- **Features:** 78 features from raw packet headers/payloads
- **Description:** Utilize Scapy for live traffic capture and processing of network packets in real-time, enabling production environment deployment with minimal delays and packet losses.

**FR-8: Cyber Range Simulation (MUST)**
- **Categories:** 15+ attack types
- **Mode:** Real-time attack simulation with streaming inference
- **Source:** Pre-extracted feature vectors from CIC-IDS2017
- **Description:** Enable simulated attack testing for security analyst training and system validation without requiring actual malicious network traffic.

**FR-9: Analytics Dashboard (MUST)**
- **Tabs:** 8 specialized analytics views
  1. AA-RF Analysis
  2. Ensemble IF breakdown
  3. Zero-Day Detection stats
  4. XAI Explainability
  5. Adversarial Robustness
  6. Model Comparison
  7. Performance Metrics
  8. Feature Importance
- **Load Time:** <2 seconds
- **Description:** Comprehensive web-based interface for system observability and model performance monitoring.

**FR-10: Manual Testing Suite (SHOULD)**
- **Input:** Custom 78-feature vector injection
- **Features:** Traffic pattern builder, URL security checker, quick test presets
- **Description:** Enable researchers to input individual flow records and analyze interactions in real-time for validation and debugging purposes.

## 3.3 Non-Functional Requirements

Non-functional requirements define quality attributes specifying how well the system performs in terms of performance, usability, reliability, security, and scalability.

### Performance Requirements

**NFR-1: End-to-End Detection Latency (MUST)**
- **Target:** <100ms (95th percentile)
- **Pipeline:** Feature extraction → Ensemble IF → AA-RF → Zero-Day → SHAP
- **Critical:** Required for real-time inline network monitoring without traffic sampling
- **Description:** End-to-end detection latency budget includes all processing stages. Meeting this requirement is critical for operating without delay in network monitoring.

**NFR-2: System Throughput (MUST)**
- **Target:** ≥10,000 flows/second
- **Stability:** 24-hour continuous operation without degradation
- **Scope:** Data ingestion, feature extraction, ensemble detection, logging
- **Description:** Maintain minimum throughput representing realistic load for small to medium enterprise networks under continuous operation without performance degradation, memory leaks, or resource exhaustion.

**NFR-3: Detection Accuracy Thresholds (MUST)**
- **Overall Accuracy:** ≥97.5%
- **False Positive Rate (FPR):** ≤3% (reducing alert fatigue)
- **False Negative Rate (FNR):** ≤2.5% (ensuring threat detection)
- **Description:** Achieve and maintain high detection accuracy through multiple metrics. Both FPR and FNR thresholds must be met for operational effectiveness in production environments.

### Scalability and Reliability

**NFR-4: Horizontal Scaling Capability (COULD)**
- **Architecture:** Distributed deployment across multiple nodes
- **Scaling:** Linear throughput increase (10× with 10 nodes)
- **Method:** Traffic distribution via load balancing
- **Description:** System could be deployed in horizontally-scaled configuration with network traffic distributed across parallel instances, enabling linear throughput scaling for enterprise deployments.

**NFR-5: System Availability and Recovery (MUST)**
- **Uptime:** 99.9% availability (<9 hours downtime/year)
- **Recovery:** <10 seconds after failure
- **Features:** Health monitoring, automatic restart, graceful degradation
- **Description:** Ensure continuous network monitoring without security coverage gaps. Implement mechanisms for immediate restoration of detection process after failures.

### Security and Robustness

**NFR-6: Adversarial Robustness (MUST)**
- **FGSM Attack:** ≥85% accuracy @ ε=0.1
- **PGD Attack:** ≥80% accuracy @ ε=0.1
- **Description:** Demonstrate robustness against adversarial evasion attacks where attackers generate malicious traffic to avoid detection. Maximum perturbation per feature normalized to [0,1] range. System must function effectively against intelligent adversaries.

**NFR-7: Dashboard Responsiveness (MUST)**
- **UI Response:** <2 seconds for all renders
- **Technology:** Next.js 14 SSR, React 18 concurrent rendering
- **Optimization:** Tailwind CSS optimization
- **Description:** Ensure responsive user interface maintaining smooth interaction even under continuous data streaming.

**NFR-8: Documentation Completeness (MUST)**
- **Coverage:** 100% docstrings for all modules, classes, methods
- **Format:** Module-level documentation with Args/Returns specifications
- **Description:** Comprehensive documentation enabling system understanding, maintenance, and extension by future developers.

**NFR-9: Code Modularity (MUST)**
- **Architecture:** Loosely coupled modules with clean separation of concerns
- **Modules:** aa_rf_model.py, ensemble_isolation_forest.py, zero_day_detector.py, xai_explainer.py, model_engine.py, proxy_service.py
- **Description:** Enable independent development, testing, and deployment of components with well-defined interfaces.

**NFR-10: Test Coverage (SHOULD)**
- **Coverage:** Unit tests for critical paths
- **Tests:** test_aa_rf.py, test_ensemble_if.py, test_feature_extractor.py, test_zero_day.py
- **Description:** Ensure system reliability through comprehensive testing of core functionality.

## 3.4 Software Requirements

The following software tools and libraries are required for developing and executing the proposed IDS:

### Backend Requirements

| Component | Technology | Version | Purpose |
|-----------|-----------|---------|---------|
| Language | Python | 3.11+ | Core implementation |
| ML Framework | scikit-learn | 1.3+ | RF, IF algorithms |
| Explainability | SHAP | 0.42+ | Feature attribution |
| Numerical | NumPy | 1.24+ | Array operations |
| Data Processing | Pandas | 2.0+ | Data manipulation |
| API Framework | Flask | 2.3+ | REST API server |
| Packet Capture | Scapy | 2.5+ | Network packet analysis |
| Balancing | imbalanced-learn | 0.11+ | SMOTE implementation |

### Frontend Requirements

| Component | Technology | Version | Purpose |
|-----------|-----------|---------|---------|
| Framework | Next.js | 14+ | React framework |
| Language | TypeScript | 5+ | Type safety |
| Styling | Tailwind CSS | 3.3+ | UI styling |
| Charts | Recharts | 2.7+ | Data visualization |
| HTTP Client | Axios | 1.4+ | API communication |

### Development Tools

- **IDEs:** VS Code, PyCharm
- **Notebooks:** Jupyter Notebook
- **Environment:** Anaconda Navigator
- **Version Control:** Git

## 3.5 Hardware Requirements

### Minimum Configuration (Development)
- **CPU:** Intel i5 8th Gen (4 cores)
- **RAM:** 8GB DDR4
- **Storage:** 50GB SSD
- **Network:** 100 Mbps
- **Performance:** ~3,000 flows/sec

### Recommended Configuration (Production)
- **CPU:** Intel i7 11th Gen (8 cores)
- **RAM:** 16GB DDR4/DDR5
- **Storage:** 100GB NVMe SSD
- **Network:** 1 Gbps Ethernet
- **Performance:** ~12,000 flows/sec

### Optimal Configuration (Research)
- **CPU:** Intel i9 12th Gen (12+ cores)
- **RAM:** 32GB DDR5
- **Storage:** 256GB NVMe SSD
- **Network:** 10 Gbps Ethernet
- **GPU:** NVIDIA RTX 3080+ (optional)
- **Performance:** ~20,000+ flows/sec

## 3.6 System Constraints

**Technical Constraints:**
- **TC-1:** Dataset dependency on CIC-IDS2017 (2017 data)
- **TC-2:** Feature extraction overhead requiring flow assembly
- **TC-3:** Python overhead versus C-based tools for packet processing

**Operational Constraints:**
- **OC-1:** Packet capture requires administrator/root privileges
- **OC-2:** Cannot process 2.8M flows in-memory on 8GB RAM systems

**Resource Constraints:**
- **RC-1:** Memory limitations for large-scale processing
- **RC-2:** CPU-bound inference without GPU acceleration

## 3.7 Assumptions

**Data Assumptions:**
- **DA-1:** Bidirectional network flows available for feature extraction
- **DA-2:** Flow duration determinable from packet timestamps

**Model Assumptions:**
- **MA-1:** Training data representative of production traffic patterns
- **MA-2:** Network flows are independently and identically distributed (i.i.d.)

**Operational Assumptions:**
- **OA-1:** Network traffic accessible for monitoring
- **OA-2:** System deployed in trusted environment

**Threat Model Assumptions:**
- **TA-1:** Attackers operate in non-white-box setting (no model access)
- **TA-2:** Adversarial perturbations limited to ≤10% (ε=0.1)

---

# CHAPTER 4: SYSTEM DESIGN

## 4.1 Introduction

The system design chapter transforms specifications established in requirements analysis into a fully realized architectural blueprint. This includes determining how components fit together, how they communicate, and how information flows through the hybrid machine learning intrusion detection system. Thoughtful design facilitates efficient execution, improves system reliability, and enables future modifications without overwhelming the existing implementation.

The Sentinel IDS architecture is designed as a modular system that efficiently incorporates multiple specialized modules for data preparation, SMOTE balancing, Random Forest training/prediction, Isolation Forest anomaly detection, hybrid decision-making, performance evaluation, and user-friendly Streamlit interface design.

## 4.2 Design Objectives

The system design prioritizes four major goals:

1. **Accurate Intrusion Detection:** Provide accurate detection for both known and unknown attack types
2. **Modular Architecture:** Enable easy debugging and enhancement through module-oriented design
3. **Fast Processing:** Ensure rapid data processing and real-time predictions
4. **Low False Positives:** Reduce false alarms through hybrid decision logic
5. **User-Friendly Interface:** Provide simple, effective UI for visualization and testing
6. **Future Scalability:** Allow for real-time deployment in production environments

## 4.3 Overall System Architecture

The Sentinel Intrusion Detection System employs a layered microservices architecture providing modularity, scalability, and maintainability. The architecture divides into four distinct layers:

### Four-Layer Architecture

**Layer 1: Presentation Layer**
- Next.js Dashboard (Port 3000)
- Cyber Range UI for attack simulation
- Analytics Interface (8 specialized tabs)
- Manual Test UI for custom traffic injection

**Layer 2: Service Layer**
- Proxy Service (Port 5001) - API Gateway, load balancing, authentication
- Brain Service (Port 5000) - ML orchestration, workflow management

**Layer 3: Model Layer**
- AA-RF Module - Adaptive hybrid classification
- Ensemble IF Module - Multi-level anomaly detection
- Zero-Day Detector - Novelty detection
- XAI Explainer - SHAP-based interpretability

**Layer 4: Data Layer**
- Feature Extractor - 78-feature computation
- Packet Capture (Scapy) - Live traffic processing
- Dataset Loader - CIC-IDS2017 ingestion

### Communication Flow

```
User Request → Presentation Layer (Next.js)
    ↓ HTTP/WebSocket
Service Layer (Proxy → Brain)
    ↓ Internal HTTP
Model Layer (AA-RF, Ensemble IF, Zero-Day, XAI)
    ↓ Feature Vectors
Data Layer (Feature Extraction, Packet Capture)
    ↓ Response
User Interface (Results + Explanations)
```

Each layer has specific responsibilities with well-defined communication protocols (HTTP for requests, WebSockets for real-time data streaming).

## 4.4 Data Flow Design

The data flow design outlines how data moves through the Sentinel IDS across three key processes: feature extraction, real-time inference, and model training.

### 4.4.1 Feature Extraction Flow

**Process Pipeline:**
1. **Packet Capture:** Raw network packets captured via Scapy
2. **5-Tuple Extraction:** (src_ip, dst_ip, src_port, dst_port, protocol)
3. **Bidirectional Flow Grouping:** Combine forward and backward packets
4. **Feature Computation:**
   - **Temporal (27):** Flow Duration, IAT statistics, Active/Idle times
   - **Statistical (22):** Packet counts, length statistics, byte counts
   - **Protocol (15):** TCP flags, header lengths, window sizes
5. **Min-Max Scaling:** Normalize to [0,1] range
   
$$x' = \frac{x - x_{min}}{x_{max} - x_{min}}$$

6. **Output:** Feature Vector x ∈ ℝ⁷⁸

### 4.4.2 Inference Pipeline Flow

**Multi-Stage Detection Process:**

**Stage 1: Ensemble Isolation Forest**
- Split 78-dimensional vector into 3 feature subsets
- **Temporal IF** (27 features) → s₁
- **Statistical IF** (22 features) → s₂  
- **Protocol IF** (15 features) → s₃
- **Weighted Ensemble:**

$$s_{iso} = \sum_{k=1}^{3} w_k \cdot s_k$$

where w₁=0.4, w₂=0.35, w₃=0.25

**Stage 2: AA-RF Classification**
- **Random Forest Prediction:** 100 decision trees vote
- **Probability:** p_rf = P(malicious|x)
- **Entropy Calculation:**

$$H = -\sum_{i=1}^{C} p_i \log p_i$$

- **Adaptive Weighting:**

$$W = \sigma(\alpha s_{iso} + \beta H + \gamma)$$

where σ(z) = 1/(1+e⁻ᶻ)

- **Decision Function:**

$$D(x) = W \cdot p_{rf} + (1-W) \cdot g(s_{iso})$$

where g(s) = 1 if s>0.5 else 0

- **Classification:** MALICIOUS if D(x) > 0.5, else BENIGN

**Stage 3: Zero-Day Detection**
- Activated if s_iso > 0.7 or D(x) indicates malicious
- **One-Class SVM:**

$$f(x) = \text{sign}\left(\sum_i \alpha_i K(x,x_i) - \rho\right)$$

- **RBF Kernel:** K(x,x') = e^(-γ||x-x'||²)
- If f(x) < 0: FLAG as potential ZERO-DAY

**Stage 4: Explainability**
- **SHAP Computation:**

$$\phi_j = \sum_{S \subseteq F\setminus\{j\}} \frac{|S|!(|F|-|S|-1)!}{|F|!} [f_{S \cup \{j\}} - f_S]$$

**Output:** {Label, Confidence, SHAP Values, Attack Signature}

### 4.4.3 Training Pipeline

**Comprehensive Model Development Process:**

1. **Data Loading:** CIC-IDS2017 Dataset (2.8M flows)
2. **Preprocessing:**
   - Handle Missing/Infinite values
   - Remove duplicates
   - Label encoding

3. **Class Balancing:**
   - Apply SMOTE to minority classes
   - **SMOTE Formula:**

$$x_{new} = x_i + \lambda(x_{nn} - x_i)$$

where λ ∈ [0,1], x_nn is k-nearest neighbor

4. **Train/Test Split:** 80/20 stratified split

5. **Parallel Training:**
   - **Ensemble IF Training:**
     - Train Temporal IF (contamination=0.1)
     - Train Statistical IF (contamination=0.1)
     - Train Protocol IF (contamination=0.1)
     - Optimize weights via Grid Search
   
   - **Random Forest Training:**
     - n_estimators=100, max_depth=20
     - class_weight='balanced'
     - Hyperparameter tuning via GridSearchCV
   
   - **Zero-Day Training:**
     - Train One-Class SVM (benign only, nu=0.05)
     - Fit Isotonic Regression calibration

6. **Model Integration:** Combine into AA-RF architecture
7. **Persistence:** Save models (.pkl files)
8. **Evaluation:** Compute metrics (Accuracy, F1, AUC, FPR, FNR)

## 4.5 Module-Level Design

### 4.5.1 AA-RF Module

**Purpose:** Hybrid supervised-unsupervised classification with adaptive weighting

**Inputs:**
- Feature vector: x ∈ ℝ⁷⁸
- Anomaly score: s_iso ∈ [0,1]

**Outputs:**
- Prediction: ŷ ∈ {benign, malicious}
- Confidence: p ∈ [0,1]
- Attack type (if malicious)

**Algorithm:**
```
function aa_rf_predict(x, s_iso):
    # Random Forest probability
    p_rf = random_forest.predict_proba(x)[1]
    
    # Shannon entropy
    probs = random_forest.predict_proba(x)
    H = -sum(p * log(p) for p in probs if p > 0)
    
    # Adaptive weighting
    W = sigmoid(alpha * s_iso + beta * H + gamma)
    
    # Anomaly transformation
    g_s = 1.0 if s_iso > 0.5 else 0.0
    
    # Final decision
    D = W * p_rf + (1 - W) * g_s
    
    return "Malicious" if D > 0.5 else "Benign", D
```

**Learned Parameters:**
- α = 2.5 (anomaly weight)
- β = -1.8 (entropy weight, negative to prefer low entropy)
- γ = 0.3 (bias term)

### 4.5.2 Ensemble Isolation Forest Module

**Purpose:** Feature-specialized anomaly detection

**Inputs:** Feature vector x ∈ ℝ⁷⁸

**Outputs:**
- Ensemble anomaly score: s_iso ∈ [0,1]
- Individual scores: s_temporal, s_statistical, s_protocol

**Feature Partitioning:**

| IF Model | Features | Count |
|----------|----------|-------|
| Temporal | Flow Duration, IAT Mean/Std/Max/Min, Active/Idle times | 27 |
| Statistical | Packet Counts, Length stats, Byte Counts, Variance | 22 |
| Protocol | TCP Flags, Header Lengths, Window Sizes, Port info | 15 |

**Isolation Forest Anomaly Score:**

$$s(x) = 2^{-\frac{E(h(x))}{c(n)}}$$

where:
- h(x) = path length to isolate x
- c(n) = average path length: $c(n) = 2H(n-1) - \frac{2(n-1)}{n}$
- H(i) = harmonic number: H(i) = ln(i) + 0.5772

### 4.5.3 Zero-Day Detector Module

**Purpose:** Detect novel attacks via one-class learning

**Training:** Benign traffic only

**Algorithm:** One-Class SVM with RBF kernel

**Decision Function:**

$$f(x) = \text{sign}\left(\sum_{i=1}^{n_{sv}} \alpha_i K(x, x_i) - \rho\right)$$

**RBF Kernel:**

$$K(x,x') = \exp\left(-\gamma||x-x'||^2\right)$$

**Probability Calibration:**

$$\hat{P}(zero-day|x) = \text{IsotonicRegression}(f(x))$$

**Parameters:**
- nu = 0.05 (expected outlier fraction)
- gamma = 'auto' (1/n_features)
- kernel = 'rbf'

### 4.5.4 XAI Explainer Module

**Purpose:** Provide interpretable explanations via SHAP

**Method:** TreeSHAP for tree-based models

**SHAP Value Computation:**

$$\phi_j(x) = \sum_{S \subseteq F \setminus \{j\}} \frac{|S|!(|F|-|S|-1)!}{|F|!} [f_{S \cup \{j\}}(x_{S \cup \{j\}}) - f_S(x_S)]$$

**Inputs:** 
- Trained model (Random Forest)
- Feature vector x
- Background dataset

**Outputs:**
- SHAP values for all 78 features
- Top-K most important features
- Attack signature (decision tree rules)

**Performance:** <50ms computation per prediction

## 4.6 Advantages of the Current Design

✅ **Hybrid Detection:** Combines supervised RF and unsupervised IF for known and unknown attacks  
✅ **Adaptive Processing:** Dynamic weighting adjusts impact of anomaly and classifier scores  
✅ **High Performance:** 97.5% accuracy, 87.5% zero-day detection  
✅ **Low False Positives:** 21% FPR reduction vs single IF  
✅ **Real-Time Capability:** <100ms latency, 12,000+ flows/sec  
✅ **Explainable:** SHAP-based explanations within 50ms  
✅ **Compliance Ready:** GDPR Article 22 compliant explainability  
✅ **Modular Architecture:** Independent deployment and scaling  
✅ **User-Friendly:** Comprehensive web dashboard with 8 analytics tabs

## 4.7 Design Validation

The proposed architecture has been validated through:
- **Functional Testing:** All requirements FR-1 to FR-10 implemented
- **Performance Testing:** NFR-1 to NFR-10 thresholds met
- **Security Testing:** Adversarial robustness evaluation
- **Usability Testing:** Dashboard responsiveness and UX validation
- **Scalability Testing:** Horizontal scaling capability confirmed

The modular design enables independent development, testing, and deployment while maintaining system coherence through well-defined interfaces and communication protocols.

---

**END OF PART 2**

*This document contains Chapter 3 (Requirement Analysis) and Chapter 4 (System Design). Part 3 will include Chapters 5-6 (Methodology and Results), and Part 4 will include Chapter 7 (Conclusion and Future Work) with References.*
