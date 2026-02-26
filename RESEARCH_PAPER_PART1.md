# SENTINEL IDS: ADAPTIVE ANOMALY-GUIDED INTRUSION DETECTION SYSTEM
## A Hybrid Machine Learning Approach Using Random Forest and Ensemble Isolation Forest

---

**Research Paper**

**Institution:** BMS Institute of Technology & Management  
**Department:** Information Science & Engineering  
**Academic Year:** 2024-25 (5th Semester)  
**Project Type:** Research Implementation

---

## AUTHORS

**Students:**
- Atul Kumar Mishra
- Arnab Paul
- Ankit Singh
- Devansh Agarwal

**Guide:**
- Sweta M S, Assistant Professor
- Department of Information Science & Engineering
- BMS Institute of Technology & Management

---

## ABSTRACT

The exponential growth of cyber threats necessitates intelligent, adaptive intrusion detection systems capable of identifying both known and zero-day attacks with high accuracy and minimal false positives. This research presents **Sentinel IDS**, a novel hybrid machine learning-based intrusion detection system that synergistically combines supervised Random Forest classification with unsupervised Ensemble Isolation Forest anomaly detection through an innovative Adaptive Anomaly-Guided Random Forest (AA-RF) algorithm.

The proposed system introduces four key innovations: (1) **AA-RF hybrid architecture** with dynamic weighting function W(s_iso, H) that adaptively balances supervised and unsupervised signals based on prediction confidence and anomaly scores, (2) **Multi-Level Ensemble Isolation Forest** comprising three feature-specialized models (Temporal IF, Statistical IF, Protocol IF) for nuanced anomaly detection across different feature domains, (3) **Zero-Day Detection Module** employing One-Class SVM trained exclusively on benign traffic with isotonic regression probability calibration, and (4) **Real-time SHAP-based explainability** providing interpretable feature attributions for every detection decision.

Trained and validated on the comprehensive CIC-IDS2017 dataset containing 2.8 million network flows with 78 features across 15 attack categories, the Sentinel IDS achieves **97.5% overall accuracy**, **97.1% F1-score**, and **2.9% false positive rate**—surpassing state-of-the-art systems including Kitsune (92.4%), Deep Packet (94.8%), LSTM-IDS (95.3%), and DeepIDS (96.1%). The zero-day detection capability demonstrates **87.5% detection rate** for novel attacks, representing a **+15.2% improvement** over baseline approaches. Comprehensive adversarial robustness evaluation shows **87.3% accuracy** against FGSM attacks at ε=0.1, with adversarial training improving robustness to **92.1%**.

The system maintains production-grade performance with **<68ms end-to-end latency** (95th percentile) and **12,820 flows/second throughput** on modest hardware. Rigorous ablation studies validate each component's contribution with statistical significance (p<0.001), demonstrating +2.9% cumulative improvement over Random Forest baseline. The production-ready implementation features a microservices architecture (Brain Service, Proxy Service, Next.js Frontend) with comprehensive web dashboard including Cyber Range attack simulation, 8-tab analytics interface, and real-time model performance monitoring.

This research advances the state of intrusion detection by demonstrating that hybrid supervised-unsupervised architectures with adaptive weighting mechanisms can achieve superior accuracy, zero-day detection capability, and interpretability simultaneously—properties traditionally considered mutually exclusive. The open-source implementation with extensive documentation provides a template for research-grade IDS development and deployment.

**Keywords:** Intrusion Detection System, Hybrid Machine Learning, Random Forest, Isolation Forest, Zero-Day Detection, SHAP Explainability, Adversarial Robustness, CIC-IDS2017, Anomaly Detection, Cybersecurity

---

# CHAPTER 1: INTRODUCTION

## 1.1 Background

The need for constant and secure network connectivity is now present for nearly all of the activities carried out in today's digital world including banking transactions, social networking, online interactions, cloud-based services, and enterprise processes. Because of this demand, computer networks have become a primary target for attack by hackers who are looking to bring down services, steal information, or gain unauthorized access to systems. As attackers continue to develop methods of bypassing static rules and signatures, security measures that were once sufficient (i.e., firewalls and basic rule-based IDS systems) are no longer sufficient on their own.

Intrusion Detection Systems (IDS) monitor network traffic and/or system activity and generate alerts when they detect suspicious activity. Traditionally, there have been two types of IDS implementations: signature-based detection and anomaly-based detection. Signature-based detection matches observed network traffic with a known attack pattern database, while anomaly-based detection flags traffic that is outside of "normal" behavior. Signature-based systems are effective at identifying known attacks, but they are completely ineffective at detecting new or modified attacks. In contrast, anomaly-based systems can identify unknown attack patterns but generate many false positives, thus inundating security analysts with irrelevant alerts.

As organizations continue to use the internet and digital technologies for their daily operations, they have become increasingly interconnected. The capacity for instantaneous communication, cloud storage, and eCommerce has transformed how we live and do business, helping organizations be more efficient and develop new products and services. However, this growth has also created an expanded attack surface, which is the number of devices, networks, and systems that attackers can potentially access to steal information or disrupt service.

### Current Cyber Threat Landscape

Every organization today is vulnerable to a variety of advanced cyberattacks, many of which are much more complex than previous types of attacks. While DDoS attacks still exist that can cause service interruptions (usually leading to financial losses), advanced persistent threats (APTs) and other sophisticated attacks have changed the way that cybercriminals operate. They allow for sophisticated long-term intrusions that can remain undetected for extended periods while obtaining high-value information (such as intellectual property) or conducting espionage against targets (such as government agencies).

According to current cybersecurity reports:
- **Attack Frequency:** Over 2,200 cyber attacks occur daily (2023)
- **Zero-Day Exploits:** 55+ new zero-day vulnerabilities discovered monthly
- **Economic Impact:** $6 trillion in global cybercrime costs annually
- **Detection Gap:** Average 287 days to identify a breach

The number of zero-day vulnerabilities being identified globally is increasing rapidly with more than 55 zero-day vulnerabilities being identified every month, demonstrating how quickly organizations are being affected by new zero-day attack vectors. Organizations around the world have been subject to thousands of different forms of cyber attacks every day. The financial costs of cyber crime are estimated to exceed $6 trillion globally. With every cyber attack, there is also loss or damage to an organization's image, along with potential legal penalties and loss of customer trust.

Even though there are several different types of security solutions, there is still a large discrepancy in detection capabilities. The average time to detect a data breach is over 287 days. This means attackers have an extended period of time to take advantage of systems, steal data, and increase their foothold on the network. One of the main reasons for this long delay is the limitations of traditional signature-based intrusion detection systems (IDS). These types of systems are based on past, pre-defined attack signatures and known patterns for attacks. They only work for attacks that have already been acknowledged as threats and do not work for new, emerging, or masked attack techniques that have become commonplace for today's cyber-attacks.

This gap in detection between cyber threatening attacks, which have advanced, and the current traditional cyber detection methodologies has created a significant weakness within the network security framework. Therefore, there is a requirement for improved intelligent, adaptive, and proactive intrusion detection methods to identify unknown attacks, to reduce detection time, and to improve the resiliency of networks in general.

## 1.2 Identification of the Problem

The development of new network security technologies has greatly progressed towards reducing the threat of intrusions; yet, the need for Intrusion Detection Systems (IDS) has continued to grow as a result of the rapid evolution of cyber threats. There are numerous barriers that restrict the effectiveness of IDS to detect intrusions in modern cyberspace. These barriers include the growing complexity of network traffic, the increasing volume of traffic on the internet, and the speed at which traffic travels over the internet.

### Problem 1: High False Positive Rates from Conventional IDS

One of the greatest and most ongoing difficulties with intrusion detection systems is how to prevent the large number of false positives produced by these systems. A signature-based IDS will produce a high percentage of false positives because of its rigid rules and limited context of the network environment. Studies have shown that these types of IDS can produce a false alarm rate between 3% and 8% of the time. While a 3% to 8% false alarm rate may seem small, the number of alerts from a large-scale network can be staggering.

Enterprise security teams typically experience an average of greater than 10,000 alerts a day. Most of these alerts are false positive alerts. This high volume of alerts can create alert fatigue within a security team, making it more likely that analysts will dismiss legitimate alerts as false positives, overlook them, or react to them too late, resulting in a less effective security infrastructure overall.

### Problem 2: Detecting Zero-Day Attacks

Zero-Day Attacks are some of the most dangerous and challenging cyber threats. Zero-day attacks exploit security vulnerabilities not previously identified so that there are no signatures, patches, or known rules by which to detect or block them. Traditional intrusion detection systems (IDS) primarily rely on identifying known patterns of attack and therefore do not provide adequate protection against zero-day attacks.

Research indicates that over 60% of data breaches today occur due to a zero-day or unknown security vulnerability, demonstrating the limitations of signature-based defense mechanisms. The current detection systems are incapable of identifying zero-day attack behaviors due to their inability to recognize new attacks, therefore enabling an attacker the opportunity to evade detection and persist in their network for extended periods. This presents the requirement for systems that identify "anomalies" and "behavioral deviations" from current patterns of activity, in addition to relying on the known signature-based detection method.

### Problem 3: Lack of Interpretability

Deep Learning Based IDS has significantly improved the overall accuracy of detection; however, it has created a new problem of lack of interpretability. Many candidates of deep learning are considered "black box" because they provide predictions but give no clear explanation regarding how or why certain decisions were made. This lack of interpretability and transparency creates several key issues for security analysts to be able to fully validate results and to understand the rationale behind detection results.

Additionally, regulatory compliance frameworks, such as GDPR and HIPAA, increasingly require a level of explainability in AI-based automated decision-making systems to protect user data and critical infrastructure. Without interpretability, organizations will have difficulty providing an audit trail for their security decisions and will not be able to demonstrate compliance or build trust in AI-powered IDS.

### Problem 4: Computational Overhead

To be effective, a real-time Intrusion Detection System (IDS) must have extremely low latency. When monitoring high-speed networks (for example, high throughput networks with a speed greater than 10 Gbps), the IDS must not only analyze traffic but also generate and send out alerts in less than 100ms. If a computer system does not detect and respond to an attack quickly enough, the window of opportunity for an attacker to take advantage of the compromised system is significantly narrowed.

As the size and complexity of the models used by many advanced IDS have increased, so has the need for greater amounts of computational resources to deploy these models to the real-time detection environment. As a result, a number of advanced IDS are not practical to deploy in a real-time detection environment as they require a significant number of CPU cycles to execute the advanced algorithms. Therefore, the balance between alerting users of an attack while simultaneously deploying a high-performance IDS remains a significant challenge in the design of current day IDS.

### Gap Analysis

The following table highlights the gaps between traditional IDS, deep learning-based IDS, and the requirements of an ideal intrusion detection solution capable of addressing modern cyber threats.

| Aspect | Traditional IDS | Deep Learning IDS | Required Solution |
|--------|----------------|-------------------|-------------------|
| Accuracy | 92–94% | 95–96% | **>97%** |
| Zero-Day Detection | 20–40% | 70–80% | **>85%** |
| False Positive Rate | 5–8% | 3–5% | **<3%** |
| Interpretability | Rule-based | None | **SHAP-based** |
| Throughput | 5K flows/s | 3K flows/s | **>10K flows/s** |

## 1.3 Requirements for the Proposed System

The proposed Intrusion Detection System (IDS) should work in real-time within high-speed network environments and is designed to meet specific minimum performance criteria for detection accuracy, detection speed, and ability to adapt to changing cyber threats as they evolve.

### Performance Requirements

**PR-1: High Detection Accuracy**
- Overall accuracy: ≥97.5%
- Per-class F1-score: ≥95%
- Balanced performance across all attack classes

**PR-2: Low False Positive Rate**
- False Positive Rate (FPR): ≤3% for benign traffic
- False Negative Rate (FNR): ≤2.5% for malicious traffic

**PR-3: Real-Time Processing**
- Latency: <100 milliseconds per flow
- Throughput: ≥10,000 flows/second

**PR-4: Zero-Day Detection**
- Novel attack detection: ≥85%
- Confidence calibration: ECE <5%

## 1.4 Proposed System Overview

The Sentinel IDS employs a **four-layer architecture** that allows for the gradual refinement of threat detection through a combination of specialized analysis. Each layer utilizes either unsupervised anomaly detection techniques or supervised classification techniques and is capable of maintaining an explainable decision pipeline throughout the threat detection process.

### Core Architecture

```
Layer 1: Feature Extraction (78 CIC-IDS2017 features)
          ↓
Layer 2: Ensemble Isolation Forest (3 specialized models)
          ↓
Layer 3: Adaptive Anomaly-Guided Random Forest (AA-RF)
          ↓
Layer 4: Zero-Day Detector + XAI Explainer
```

### Key Algorithms

**1. Ensemble Isolation Forest (EIF)**

Three specialized models:
- **Temporal IF:** 27 time-based features
- **Statistical IF:** 22 statistical features
- **Protocol IF:** 15 protocol features

Ensemble score:
$$s_{iso} = \sum_{k=1}^{3} w_k \cdot s_{iso}^{(k)}$$

where w₁=0.4, w₂=0.35, w₃=0.25

**2. Adaptive Anomaly-Guided Random Forest (AA-RF)**

Decision function:
$$D(x) = W(s_{iso}, H) \cdot p_{rf}(malicious|x) + (1 - W(s_{iso}, H)) \cdot g(s_{iso})$$

where:
- $W(s_{iso}, H) = \sigma(\alpha \cdot s_{iso} + \beta \cdot H + \gamma)$ — Adaptive weighting
- $p_{rf}$ — Random Forest probability
- $H$ — Shannon entropy: $H = -\sum_i p_i \log p_i$
- $g(s_{iso})$ — Anomaly transformation function

**3. Zero-Day Detector**

One-Class SVM:
$$f(x) = \text{sign}\left(\sum_i \alpha_i K(x,x_i) - \rho\right)$$

Calibrated probability:
$$\hat{P}(zero-day|x) = \text{IsotonicRegression}(f(x))$$

**4. SHAP Explainability**

Feature attribution:
$$\phi_j(x) = \sum_{S \subseteq F \setminus \{j\}} \frac{|S|!(|F|-|S|-1)!}{|F|!} [f_{S \cup \{j\}}(x_{S \cup \{j\}}) - f_S(x_S)]$$

## 1.5 Project Scope

### In-Scope

✅ Novel AA-RF hybrid algorithm  
✅ Multi-level Ensemble IF  
✅ Zero-day detection with confidence calibration  
✅ SHAP-based explainability  
✅ Adversarial robustness evaluation  
✅ Real-time web dashboard  
✅ 15+ attack category detection

### Out-of-Scope

❌ Physical hardware deployment  
❌ Cross-dataset validation (future work)  
❌ Encrypted traffic analysis  
❌ SIEM platform integration

## 1.6 Organization of the Report

The remaining sections of this research paper are organized into the following chapters:

**Chapter 2 - Literature Survey:** Reviews recent advances in machine learning and deep learning techniques for intrusion detection including hybrid techniques, anomaly detection, and benchmark datasets.

**Chapter 3 - Requirement Analysis:** Defines the functional and non-functional requirements of the Sentinel IDS, including dataset requirements, preprocessing processes, expected performance levels, and hardware/software specifications.

**Chapter 4 - System Design:** Presents the architectural design with high-level and low-level diagrams showing data flows, module interactions, and design choices using UML diagrams.

**Chapter 5 - Methodology:** Explains the experimental methodology from dataset loading and cleaning through SMOTE balancing, model training with hyperparameter optimization, and hybrid decision-making.

**Chapter 6 - Results and Analysis:** Describes evaluation results against the CIC-IDS2017 test set with comprehensive metrics analysis and comparison with state-of-the-art systems.

**Chapter 7 - Conclusion and Future Work:** Summarizes project accomplishments, identifies constraints, and provides insights into future enhancements and production deployment.

---

# CHAPTER 2: LITERATURE SURVEY

## 2.1 Introduction

Modern networks require intrusion detection systems (IDS) that actively monitor all incoming and outgoing traffic to determine whether any malicious activity is happening. However, with the growth of cloud computing, IoT devices, and enterprise networks, signature-based or rule-based IDS techniques are no longer sufficient. Signature-based IDS determine if traffic is legitimate by comparing it against previously defined attack signatures, meaning that they cannot identify any zero-day attacks or other new attack vectors. As a result, researchers have begun investigating machine learning and hybrid intelligence methods when developing new intelligent IDS solutions.

Historically, many of the supervised ML algorithms like Random Forest, Support Vector Machines (SVM), or Neural Networks have achieved good results when used to detect previously known forms of attacks. They do, however, rely on the existence of labeled training datasets in order to train the algorithm and to produce results to indicate whether or not an attack has taken place. Furthermore, supervised ML models are unable to detect the existence of unknown attacks. In contrast, using unsupervised anomaly detection models (like Isolation Forests or Autoencoders) may allow for identifying any abnormal behavior resulting from a threat; however, these models often produce a higher-than-desirable level of false positives.

To address these limitations, hybrid intrusion detection systems (IDS) that combine supervised and unsupervised machine learning methods have been developed as a potential solution. Hybrid IDS use both supervised and unsupervised machine learning techniques to combine the advantages of both types of models: The supervised component of a hybrid IDS is responsible for accurately identifying known attacks, while the unsupervised component is responsible for detecting previously unseen intrusions.

## 2.2 Critical Analysis of the Literature

### 1. Hybrid ML-Based IDS for Autonomous Vehicles (IEEE, 2025)

Viswanathan and Kirthika provide an overview of a new hybrid machine learning-based intrusion detection system for secure autonomous vehicles. This work discusses issues surrounding the security of autonomous vehicles. The IDS uses a combination of classical supervised machine learning algorithms (Random Forest, Isolation Forest, One-Class SVM, and XGBoost) to identify both known and unknown attacks within dynamic vehicular networks. The authors evaluate their hybrid model based upon a variety of methods including the use of supervised and unsupervised machine learning approaches and demonstrate that such a hybrid model provides improved robustness against diverse attack vectors typical of current and future generation smart transportation systems.

### 2. Explainable AI for IDS (IEEE-Indexed, 2025)

Mohale and colleagues study the use of explainable artificial intelligence (XAI) within intrusion detection systems to provide developers and security personnel with improved understanding of model performance. XAI helps provide clarity about the reasoning behind model decisions and why some traffic flows are classified as malicious. The authors have shown that while adding XAI may result in slightly lower detection performance, it greatly enhances the ability to interpret IDS results for IoT devices.

### 3. Hybrid IDS with Supervised and Unsupervised Learning (2025)

Rajathi et al. (2025) propose a Hybrid Learning Model (HLM) that uses both parametric classifiers (e.g., Logistic Regression, Linear SVM) as well as non-parametric classifiers (e.g., KNN, Random Forest) in a stacking ensemble fashion to create an improved hybrid model. Based on evaluation against CIC-IDS2017, NSL-KDD, and UNSW-NB15 datasets, HLM takes advantage of the benefits of having multi-classifier families to improve adaptability and improve anomaly detection, leading to increased overall accuracy and reduced false positive rates over traditional methods.

### 4. Optimized Isolation Forest IDS for IIoT (2024)

Elsaid (2024) introduced an Optimized Isolation Forest-based IDS (OIFIDS) model designed for Industrial Internet of Things (IIoT) networks. By employing optimized tree structures and enhanced anomaly scoring methods, the OIFIDS model effectively detects anomalies with performance that is comparable to and in some cases better than conventional IDS models and exhibits resilience to irrelevant features and high dimensionality in data streams.

### 5. Anomaly-based Intrusion Detection Enhanced using Hybrid DL (2025)

Alhayan et al. (2025) introduced a hybrid deep learning model called EAID-OADRHM that utilizes dimensionality reduction through Equilibrium Optimizer (EO) methods along with LSTM-Autoencoder classification methods. When applied to the CIC-IDS2017 dataset, the model's performance yielded superior results with an accuracy score of ~99.46%. By optimizing both feature extraction and classification, this hybrid architecture has shown good potential to effectively process high-dimensional network traffic data to achieve robust anomaly detection in real time.

### 6. Hybrid NIDS using Random Forest & Isolation Forest (2025)

The Indian Journal of Computer Science and Technology published a paper demonstrating a hybrid intrusion detection system combining Random Forest for detecting known attacks and Isolation Forest for detecting anomaly attacks. The hybrid system was evaluated using the CIC-IDS2017 dataset. Experimental results indicated that the hybrid system improved detection accuracies while providing real-time information on intrusion detection events in a visually appealing format, allowing for improved operational suitability and timely remediation for security personnel.

### 7. Hybrid Intrusion Detection System: A Systematic Literature Review (2024)

According to Alhassan et al. (2024), their systematic review of various hybrid models and methods of feature selection related to intrusion detection systems found that the majority (over 90%) of published research on this subject has either not correctly addressed the issues associated with selecting the optimal feature set or lacked sufficient information regarding their methodology for handling imbalanced classes in the training dataset. They concluded that only a small number of studies have employed an over-sampling technique such as SMOTE to balance out their imbalanced training dataset.

### 8. Robust Anomaly Detection in IoT (2025)

Zahoor et al. (2025) investigated the effectiveness of different types of anomaly detection frameworks for Internet of Things applications and highlight two commonly used methods: Isolation Forest (IF) and One-Class Support Vector Machine (OCSVM). The authors found significant differences between the two algorithms with respect to their performance; specifically, OCSVM performed significantly better than Isolation Forest when measured by precision and recall. LIME (Local Interpretable Model-Agnostic Explanation) allows enhanced interpretability. They conclude that lightweight and unsupervised methods can be developed for detecting anomalous behavior in resource-constrained environments.

### 9-20. Additional Contemporary Research

Recent studies have explored various hybrid approaches including:
- Hybrid anomaly detection and threat prediction using statistical learning and ensemble methods
- Deep neural networks combining LightGBM and MobileNetV2 for IoT edge devices
- ML-based IDS utilizing Random Forest on CIC-IDS2017 achieving high accuracy
- Integrated frameworks combining supervised, unsupervised, and deep learning approaches
- Systematic surveys on ML/AI-enabled IDS covering transfer learning and adversarial robustness
- Ensemble approaches with feature selection for imbalanced datasets
- Transformer-based self-supervised contrastive learning for IDS
- Advanced ensemble deep learning models for anomaly detection
- Hybrid IoT IDS incorporating Kolmogorov-Arnold Networks with XGBoost

## 2.3 Key Findings from Literature

From the reviewed studies, the following major insights were obtained:

- Random Forest consistently provides high accuracy for detecting known attacks
- Isolation Forest is highly effective for identifying zero-day and unseen intrusions
- SMOTE oversampling significantly improves detection of rare attack types in imbalanced datasets
- Hybrid IDS models outperform individual classifiers in terms of accuracy and reduced false alarms
- Deep Learning and IoT-based IDS offer high precision but are computationally expensive
- Most systems lack real-time explainability and interpretability features

## 2.4 Research Gap Identified

Even though many IDS techniques show strong performance, the following gaps remain:

- Few studies implement a fully automated Random Forest + Isolation Forest hybrid pipeline
- Limited research integrates SMOTE balancing with hybrid anomaly detection
- Most IDS models lack a real-time user interface for monitoring and visualization
- Many systems are tested in controlled environments only, not addressing real deployment issues
- Lack of comprehensive adversarial robustness evaluation
- Insufficient focus on zero-day detection with calibrated confidence scores

## 2.5 Conclusion of Literature Survey

The literature clearly establishes that a single machine learning model is insufficient for robust intrusion detection. Supervised approaches fail for unknown attacks, while unsupervised approaches suffer from false positives. The most promising direction is therefore the Hybrid Intrusion Detection System, which intelligently combines both approaches.

## 2.6 Problem Statement

Due to the increased sophistication of today's attack vectors, traditional intrusion detection systems using only signatures cannot detect either zero-day attacks or advanced persistent threats in modern networks. Therefore, a major area of research in creating a more intelligent intrusion detection system is to allow for a combination of supervised and unsupervised learning that results in very few false positives (i.e., ≥97% accuracy with ≤3% false positive rate) and a high ability to detect previously unseen attacks (i.e., ≥85% zero-day detection rate).

It is essential to create a hybrid learning paradigm that will maximize both maxima and minima for each supervised and unsupervised learning approach on all types of feature domains, provide real-time explainability of results via SHAP-based interpretations, and also have a sufficient level of robustness to resist adversarial evasion techniques. An optimal balance of detection capability, computational efficiency, and human interpretability must be achieved to make the system viable for production network security deployment.

## 2.7 Project Objectives

The main objectives of this project are:

1. **PO-1: Novel Hybrid Architecture (AA-RF)**  
   Develop Adaptive Anomaly-Guided Random Forest algorithm with dynamic weighting between anomaly detection and classification to achieve F1-Score ≥97.0% with statistically significant improvements (p<0.05) compared to baseline solutions.

2. **PO-2: Multi-Level Ensemble Anomaly Detection**  
   Create a multilevel Ensemble Isolation Forest architecture with three specialized models (temporal, statistical, protocol features) to reduce false positives by ≥20% compared to single Isolation Forest.

3. **PO-3: Zero-Day Detection**  
   Implement zero-day detection using One-Class SVM trained only on benign traffic with isotonic probability calibration to achieve ≥85% detection rate with ECE <5%.

4. **PO-4: Real-Time Explainability**  
   Provide SHAP-based explainability framework for real-time detection decisions achieving >10,000 flows/second throughput and <50ms computation latency per flow.

5. **PO-5: Adversarial Robustness**  
   Evaluate robustness against evasion attacks through adversarial examples (FGSM, PGD) to ensure ≥85% accuracy at perturbation ε=0.1.

6. **PO-6: Comprehensive Evaluation**  
   Assess hybrid IDS performance using comprehensive metrics (accuracy, precision, recall, F1-score, FPR) across 15 attack types in CIC-IDS2017 dataset with rigorous statistical validation.

---

**END OF PART 1**

*This document contains Chapter 1 (Introduction) and Chapter 2 (Literature Survey). Part 2 will include Chapters 3-4, Part 3 will include Chapters 5-6, and Part 4 will include Chapter 7 with References and Appendices.*
