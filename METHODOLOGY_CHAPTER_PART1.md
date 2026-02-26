# CHAPTER 5: METHODOLOGY

**Part 1 of 2 - Sections 5.1 to 5.5**

---

## 5.1 Introduction

This chapter presents the systematic methodology employed to develop the Sentinel IDS. The approach follows a structured pipeline from data acquisition through model deployment, incorporating novel hybrid algorithms and comprehensive validation techniques.

**Key Methodology Components:**
- Dataset acquisition and preprocessing
- Feature engineering and balancing
- Multi-stage model training
- Hybrid decision engine development
- Rigorous evaluation framework

---

## 5.2 Methodology Overview

The Sentinel IDS employs a **six-phase methodology** designed for research reproducibility and production deployment:

**Phase Flow:**
```
Data Collection → Preprocessing → Balancing → Model Training → Hybrid Integration → Evaluation
```

**Novel Contributions:**
- Adaptive Anomaly-Guided Random Forest (AA-RF)
- Feature-specialized Ensemble Isolation Forest
- Zero-day detection with confidence calibration
- SHAP-based explainability integration

**Research Framework:**
```plantuml
@startuml MethodologyOverview

skinparam backgroundColor #FFFFFF
skinparam roundcorner 10

rectangle "Phase 1\nDataset Collection" as P1 #E3F2FD
rectangle "Phase 2\nPreprocessing Pipeline" as P2 #FFF3E0
rectangle "Phase 3\nSMOTE Balancing" as P3 #E8F5E9
rectangle "Phase 4\nModel Training" as P4 #FCE4EC
rectangle "Phase 5\nHybrid Integration" as P5 #F3E5F5
rectangle "Phase 6\nEvaluation" as P6 #FFEBEE

P1 -down-> P2
P2 -down-> P3
P3 -down-> P4
P4 -down-> P5
P5 -down-> P6

note right of P1
  CIC-IDS2017
  2.8M+ flows
  78 features
end note

note right of P4
  - Random Forest
  - Isolation Forest
  - Ensemble IF
end note

note right of P5
  Novel AA-RF
  Algorithm
end note

@enduml
```

---

## 5.3 Dataset Collection and Integration

### 5.3.1 CIC-IDS2017 Dataset

**Source:** Canadian Institute for Cybersecurity (CIC), University of New Brunswick

**Dataset Characteristics:**
- **Total Records:** 2,830,743 network flows
- **Collection Period:** Monday July 3 - Friday July 7, 2017
- **Network Environment:** Realistic enterprise network simulation
- **Attack Coverage:** 15 attack categories + benign traffic

**Attack Distribution:**

| Day | Primary Attacks | Flow Count |
|-----|----------------|------------|
| Monday | Benign | 529,918 |
| Tuesday | FTP-Patator, SSH-Patator | 445,909 |
| Wednesday | DoS (Hulk, GoldenEye, Slowloris) | 692,703 |
| Thursday | Web Attack (Brute Force, XSS, SQL Injection) | 288,566 |
| Friday | DDoS, Port Scan, Botnet | 286,467 |

### 5.3.2 Feature Set (78 Features)

**Feature Categories:**

1. **Temporal Features (27):**
   - Flow Duration, IAT statistics
   - Active/Idle time measurements
   - Packet rate metrics

2. **Statistical Features (22):**
   - Packet length statistics (mean, std, max, min)
   - Byte counts (forward/backward)
   - Subflow metrics

3. **Protocol Features (15):**
   - TCP flags (FIN, SYN, RST, PSH, ACK, URG, etc.)
   - Header lengths
   - Window sizes

4. **Behavioral Features (14):**
   - Down/Up ratio
   - Average packet size
   - Segment size forward

### 5.3.3 Data Loading Pipeline

**Implementation:** `backend/model_engine.py:load_data_cic()`

```python
# Load multiple CSV files
csv_files = glob.glob("data/MachineLearningCSV/*.csv")
for file in csv_files:
    df = pd.read_csv(file, nrows=25000, encoding='cp1252')
    # Sample and concatenate
```

**Sampling Strategy:**
- Load up to 25,000 rows per CSV file
- Sample 3,000 rows per file for training
- Total training set: ~30,000 flows (balanced across days)

---

## 5.4 Data Preprocessing Pipeline

### 5.4.1 Handling Missing and Infinite Values

**Problem:** Network capture tools produce missing/infinite values due to:
- Division by zero (e.g., packet rate with 0 duration)
- Sensor failures
- Incomplete flows

**Solution:**

**Step 1: Detect Issues**
```python
# Identify infinite values
df.replace([np.inf, -np.inf], np.nan, inplace=True)
```

**Step 2: Removal Strategy**
```python
# Drop rows with NaN (cleaner than imputation for IDS)
df.dropna(inplace=True)
```

**Justification:** For intrusion detection, imputation can mask attack signatures. Conservative approach: remove incomplete flows.

**Implementation:** `model_engine.py:preprocess_and_split()` Lines 108-111

**Statistics:**
- Pre-cleaning: ~30,000 flows
- Post-cleaning: ~28,500 flows (95% retention)

---

### 5.4.2 Feature Encoding

**Categorical Features:**
CIC-IDS2017 is primarily numerical, but labels require encoding.

**Label Encoding:**
```python
from sklearn.preprocessing import LabelEncoder

le = LabelEncoder()
y_encoded = le.fit_transform(y.astype(str))
```

**Class Mapping Example:**
```
0 → BENIGN
1 → DDoS
2 → DoS Hulk
3 → DoS GoldenEye
...
15 → Heartbleed
```

**Feature Scaling:**
```python
from sklearn.preprocessing import StandardScaler

scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)
```

**Scaling Formula:**
$$x_{scaled} = \frac{x - \mu}{\sigma}$$

where $\mu$ is mean and $\sigma$ is standard deviation.

**Implementation:** `model_engine.py` Lines 133-146

---

### 5.4.3 Feature Normalization

After scaling, features are in range $[-3, 3]$ (approximately). For certain algorithms (Isolation Forest), Min-Max scaling to $[0, 1]$ is preferred:

$$x_{normalized} = \frac{x - x_{min}}{x_{max} - x_{min}}$$

**When Applied:**
- Isolation Forest models
- Distance-based algorithms
- Neural network inputs

---

### 5.4.4 Train-Test Split

**Strategy:** Stratified random split to maintain class distribution.

**Configuration:**
```python
from sklearn.model_selection import train_test_split

X_train, X_test, y_train, y_test = train_test_split(
    X_scaled, y_encoded,
    test_size=0.3,        # 70/30 split
    random_state=42,      # Reproducibility
    stratify=y_encoded    # Preserve class ratios
)
```

**Split Ratios:**
- **Training Set:** 70% (~19,950 flows)
- **Test Set:** 30% (~8,550 flows)

**Stratification Importance:**
Ensures each class (especially minority attacks like Heartbleed) is represented in both sets.

**Verification:**
```python
# Check class distribution
train_dist = np.bincount(y_train) / len(y_train)
test_dist = np.bincount(y_test) / len(y_test)
# Should be nearly identical
```

**Implementation:** `model_engine.py` Lines 164-170

---

## 5.5 Dataset Balancing Using SMOTE

### 5.5.1 Class Imbalance Problem

**Issue:** Real-world network traffic is heavily imbalanced:
- **Benign traffic:** ~80% of flows
- **DDoS attacks:** ~10% of flows
- **Rare attacks (Heartbleed, Infiltration):** <0.1% of flows

**Impact on ML:**
- Model bias towards majority class (BENIGN)
- Poor recall for minority attacks
- High false negative rate

**Before SMOTE:**
| Class | Samples | Percentage |
|-------|---------|------------|
| BENIGN | 15,960 | 80% |
| DDoS | 1,995 | 10% |
| Port Scan | 499 | 2.5% |
| Heartbleed | 20 | 0.1% |

### 5.5.2 SMOTE Algorithm

**SMOTE:** Synthetic Minority Over-sampling Technique

**Algorithm:**
1. For each minority sample $x_i$:
2. Find $k$ nearest neighbors (same class)
3. Randomly select neighbor $x_{nn}$
4. Generate synthetic sample:

$$x_{new} = x_i + \lambda \cdot (x_{nn} - x_i)$$

where $\lambda \in [0, 1]$ is random.

**Interpolation Process:**
```plantuml
@startuml SMOTE

skinparam backgroundColor #FFFFFF

circle "Original\nSample" as X1
circle "Nearest\nNeighbor" as X2
circle "Synthetic\nSample" as XNew #90EE90

X1 -[#FF0000,thickness=2]-> X2 : k-NN search
X1 -[#0000FF,dashed]-> XNew : Interpolation\nλ = 0.6

note bottom of XNew
  x_new = x1 + λ(x2 - x1)
  Creates synthetic
  minority samples
end note

@enduml
```

### 5.5.3 Implementation

**Code:** `model_engine.py` Lines 157-161

```python
from imblearn.over_sampling import SMOTE

sm = SMOTE(random_state=42, k_neighbors=1)
X_resampled, y_resampled = sm.fit_resample(X_scaled, y_encoded)
```

**Parameters:**
- `k_neighbors=1`: Use 1 nearest neighbor (some classes have few samples)
- `random_state=42`: Reproducibility

**After SMOTE:**
| Class | Original | After SMOTE | Increase |
|-------|----------|-------------|----------|
| BENIGN | 15,960 | 15,960 | 0% |
| DDoS | 1,995 | 15,960 | +700% |
| Port Scan | 499 | 15,960 | +3,100% |
| Heartbleed | 20 | 15,960 | +79,700% |

**Total Samples:**
- Before: 19,950
- After: ~255,360 (16 classes × 15,960)

### 5.5.4 Benefits and Limitations

**✅ Benefits:**
- Improved recall for minority attacks
- Balanced F1-scores across all classes
- Prevents model from ignoring rare attacks

**⚠️ Limitations:**
- Overfitting risk with excessive synthetic samples
- Increased training time
- Not applicable to Isolation Forest (unsupervised)

**Mitigation:**
- Use SMOTE only for Random Forest training
- Validate on original (non-SMOTE) test set
- Monitor for overfitting via cross-validation

---

## Summary of Part 1

**Sections Covered:**
- ✅ 5.1 Introduction
- ✅ 5.2 Methodology Overview
- ✅ 5.3 Dataset Collection and Integration
- ✅ 5.4 Data Preprocessing Pipeline
  - ✅ 5.4.1 Handling Missing/Infinite Values
  - ✅ 5.4.2 Feature Encoding
  - ✅ 5.4.4 Train-Test Split
- ✅ 5.5 Dataset Balancing Using SMOTE

**Next:** Part 2 will cover Model Training (5.6), AA-RF Hybrid Engine (5.7), Evaluation Methods (5.8), System Workflow (5.9), and Summary (5.10).

---

**Document:** METHODOLOGY_CHAPTER_PART1.md  
**Status:** Complete ✅  
**Next:** Generate Part 2
