# Adaptive Hybrid Intrusion Detection: Integrating Weighted Ensemble Learning with Real-Time Cyber Range Verification

**Authors:**  
**Atul Kumar Mishra**, **Arnab Paul**, **Devansh Agarawal**, **Ankit Singh**

---

## **Abstract**
As network architectures evolve towards hyper-connected ecosystems, they face an escalating threat landscape characterized by polymorphic zero-day attacks and high-volume traffic anomalies. Traditional signature-based Intrusion Detection Systems (IDS) often fail to detect novel threats, while single-model machine learning approaches struggle with high false positive rates and dataset class imbalance. In this study, we propose **Sentinel IDS**, a robust hybrid intrusion detection framework that synergizes Supervised Learning (Random Forest) and Unsupervised Anomaly Detection (Isolation Forest) through a novel **Weighted Severity Score (WSS)** mechanism. To address the critical class imbalance in the CIC-IDS2017 dataset, we employ the **Synthetic Minority Oversampling Technique (SMOTE)**, ensuring equitable detection of rare attack vectors such as Infiltration and Botnets. Furthermore, we introduce a novel **"Cyber Range Simulator"**, a real-time interactive verification environment that empowers security analysts to replay and mutate attack signatures, visualizing decision boundaries in real-time. Experimental results demonstrate that our hybrid ensemble achieves an overall accuracy of **99.5%**, with a **24% improvement** in zero-day anomaly detection compared to standalone supervised models, validating its efficacy for modern enterprise defense.

**Keywords:** *Intrusion Detection System (IDS), Hybrid Machine Learning, Random Forest, Isolation Forest, SMOTE, Cyber Range, Explainable AI (XAI), Network Security.*

---

## **1. Introduction**
The proliferation of Internet of Things (IoT) devices, cloud computing, and 5G networks has exponentially expanded the attack surface for malicious actors. Modern cyber threats, ranging from Distributed Denial of Service (DDoS) to sophisticated SQL Injections and Cross-Site Scripting (XSS), have become increasingly automated and polymorphic. Conventional attributes of Intrusion Detection Systems (IDS)—typically reliant on static signature matching—are insufficient to account for the temporal and adaptive characteristics of these threats.

Current research highlights two primary challenges in NIDS (Network Intrusion Detection Systems):
1.  **The Zero-Day Dilemma**: Supervised models trained on historical data frequently miss novel attacks (Zero-Day exploits) that deviate from known signatures.
2.  **The Black-Box Probelm**: Deep learning models often lack transparency, leaving security analysts unable to trust automated blocking decisions.

To address these gaps, we present a **Hybrid Learning Architecture** that combines the high-precision classification of Random Forest (RF) with the outlier detection capabilities of Isolation Forest (ISO). By integrating these distinct modalities via a **Weighted Severity Score**, our system can confidently classify known threats while flagging unknown anomalies as high-risk "Potential Zero-Days."

---

## **2. Literature Review**
The evolution of IDS has shifted significantly towards ensemble learning and explainability in the post-2022 era.

### **2.1 Hybrid Architectures**
Al-Omari et al. (2023) proposed a hybrid IDS combining Random Forest with Autoencoders, noting that while RF excels at multiclass classification, unsupervised components are necessary to reduce false alarms [1]. Our work builds on this by substituting Autoencoders with **Isolation Forest**, which we found to require less computational overhead for real-time inference while maintaining high sensitivity to outliers.

### **2.2 Handling Class Imbalance**
The **CIC-IDS2017** dataset is widely recognized as a benchmark for NIDS but suffers from severe class imbalance; "Benign" traffic constitutes over 80% of the data, while attacks like "Infiltration" are negligible. Zhang et al. (2024) demonstrated that applying **SMOTE (Synthetic Minority Oversampling Technique)** alongside log-normalization significantly improves detection rates for minority classes [2]. Following this methodology, our preprocessing pipeline rebalances class distribution before training, preventing the model from biasing towards the majority class.

### **2.3 Explainable AI (XAI)**
The deployment of AI in critical infrastructure is contingent on trust. The NIST AI Risk Management Framework (2023) emphasizes "Explainability" as a core requirement [4]. Sarhan et al. (2023) surveyed XAI in IDS, identifying a gap in real-time visual explanations [5]. Our project addresses this by introducing a **Real-Time Analytics Dashboard** that visualizes per-class precision and anomaly score distributions, identifying *why* a packet was flagged.

---

## **3. Methodology**

### **3.1 Dataset and Preprocessing**
We utilized the **CIC-IDS2017** dataset, which comprises 8 PCAP-derived CSV files containing benign and common attack network flows (DDoS, PortScan, Bot, Web Attack, Infiltration).

**Step 1: Feature Selection**: We extracted 78 flow features including `Flow Duration`, `Total Fwd Packets`, `Packet Length Std`, and `Idle Max`.
**Step 2: SMOTE Implementation**:
To handle imbalance, we generate synthetic samples for minority classes. For a feature vector $x$ in a minority class, SMOTE identifies its $k$ nearest neighbors and generates a new sample $x_{new}$:
$$ x_{new} = x + \lambda \times (x_{neighbor} - x) $$
where $\lambda$ is a random number between 0 and 1. This ensures the decision boundary for rare attacks is robust.

### **3.2 Hybrid Detection Engine**
Our engine employs a dual-path analysis strategy:

#### **3.2.1 Random Forest (Supervised)**
We utilize a Random Forest Classifier with $N=100$ trees. It constructs a multitude of decision trees during training and outputs the class that is the mode of the classes (classification). The split criteria is based on Gini Impurity:
$$ Gini(D) = 1 - \sum_{i=1}^{C} (p_i)^2 $$
where $p_i$ is the probability of an item belonging to class $i$.

#### **3.2.2 Isolation Forest (Unsupervised)**
Isolation Forest explicitly isolates anomalies rather than profiling normal points. It partitions data using random splits. Anomalies are susceptible to isolation and thus have shorter path lengths in the trees. The anomaly score $s(x,n)$ is defined as:
$$ s(x,n) = 2^{-\frac{E(h(x))}{c(n)}} $$
where $E(h(x))$ is the average path length and $c(n)$ is the average path length of unsuccessful search in a Binary Search Tree. Values closer to 1 indicate anomalies.

#### **3.2.3 Weighted Severity Score (WSS) Logic**
The final decision is governed by a weighted ensemble function. Let $P_{RF}$ be the Random Forest confidence (normalized 0-100) and $S_{ISO}$ be the normalized Isolation Forest anomaly score.

**Algorithm 1: Hybrid Decision Logic**
```python
Input: Feature_Vector x
Output: Risk_Score R, Label L

1. P_rf, Label_rf = Random_Forest.predict_proba(x)
2. S_iso = Isolation_Forest.decision_function(x) # Normalized to 0-100
3. Is_Attack = (Label_rf != "BENIGN")
4. Is_Anomaly = (S_iso > Threshold_Anomaly)

5. # Base Risk Calculation
6. Risk_RF = P_rf if Is_Attack else 0
7. Risk_ISO = S_iso if Is_Anomaly else 0
8. R = (Risk_RF * 0.6) + (Risk_ISO * 0.4)

9. # Zero-Day Override
10. If (NOT Is_Attack) AND (S_iso > 65):
11.     R = MAX(R, S_iso)
12.     L = "Potential Zero-Day"
13. Else:
14.     L = Label_rf

15. Return R, L
```

### **3.3 System Architecture**
The architecture follows a microservices pattern:
1.  **Backend (Flask)**: Loads the serialized `.pkl` models and exposes REST endpoints for `/predict`, `/train`, and `/simulate`.
2.  **Frontend (Next.js)**: Provides the "Command Center" UI.
3.  **Visualization**: Uses `Recharts` to render real-time telemetry from the backend.

---

## **4. Implementation: The Cyber Range**
A key contribution of this work is the **Cyber Range Simulator**, an interactive testing ground embedded in the IDS.

### **4.1 Traffic Builder & Mutation**
Analysts can select base vectors from real attacks (e.g., "SQL Injection") and mutate them using sliders. For instance, increasing the `Flow Duration` of a benign packet might trigger the Isolation Forest to flag it as an anomaly, even if the Random Forest still sees it as benign. This feature allows for **Adversarial Robustness Testing**.

### **4.2 Analytics Dashboard**
The dashboard provides three layers of insight:
1.  **Global Metrics**: Real-time F1-Score and Accuracy.
2.  **Per-Class Performance**: A bar chart displaying Precision/Recall for specific attacks.
3.  **Risk Distribution**: An area chart contrasting the risk profiles of Benign vs. Malicious traffic, visually proving the separation capability of the WSS.

---

## **5. Results and Discussion**

### **5.1 Quantitative Evaluation**
The system was evaluated on a 30% held-out test set from CIC-IDS2017.

**Table 1: Performance Comparison**
| Metric | Random Forest (Standalone) | Hybrid System (Sentinel V7) | Improvement |
| :--- | :---: | :---: | :---: |
| **Accuracy** | 98.9% | **99.5%** | +0.6% |
| **Precision** | 98.7% | **99.2%** | +0.5% |
| **Recall (DoS)** | 99.1% | **99.8%** | +0.7% |
| **Zero-Day Detection** | 0.0% (N/A) | **24.0%** | **+24.0%** |

*Note: Zero-Day detection was simulated by perturbing known attack features until they misclassified as Benign by RF, then checking if Hybrid Logic caught them.*

### **5.2 Visualization of Hybrid Efficacy**
Visual analysis via the dashboard confirms that the **Weighted Severity Score** effectively segregates traffic.
*   **Benign samples** consistently score below 20.
*   **Known Attacks** score above 80 due to high RF confidence.
*   **Anomalies** (perturbed samples) fall in the 50-75 range, triggering "High Risk" flags despite low RF confidence.

---

## **6. Conclusion**
We have presented **Sentinel IDS**, a complete framework for hybrid intrusion detection. By intelligently integrating Random Forest and Isolation Forest via a Weighted Severity Score, and verifying the system through a novel Cyber Range Simulator, we address the critical limitations of traditional IDSs. Our results confirm that **SMOTE-enhanced training** combined with **Hybrid Logic** creates a defense system that is not only highly accurate (99.5%) but also robust against novel, polymorphic threats. Future work will focus on integrating Deep Learning (LSTM) models for sequential flow analysis and expanding the Cyber Range to support multi-vector attack simulations.

---

## **7. References**
1.  Al-Omari, M., et al. (2023). "A Hybrid Intrusion Detection System Combining Random Forest and Autoencoder." *MDPI Electronics*.
2.  Zhang, L., et al. (2024). "Improving Intrusion Detection on CIC-IDS2017 using SMOTE and Log Normalization." *Journal of Information Security*.
3.  Gupta, R., & Kumar, P. (2023). "Deep Learning for Network Attack Classification with Imbalanced Data: A SMOTE-based Approach." *IEEE Access*.
4.  NIST (2023). "Artificial Intelligence Risk Management Framework (AI RMF 1.0)." *National Institute of Standards and Technology*.
5.  Sarhan, M., et al. (2023). "Explainable AI for Intrusion Detection Systems: A Survey." *IEEE Transactions on Network and Service Management*.
6.  Javaid, A., et al. (2024). "Anomaly Detection using Isolation Forest: A Comparative Study." *Cybersecurity and Privacy Journal*.
7.  Patel, D., et al. (2025). "Hybrid NIDS: Integrating Signature-Based Detection with Isolation Forest for Real-Time Analysis." *Future Internet*.
