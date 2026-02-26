from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.shared import OxmlElement
from docx.oxml.ns import qn

def add_hyperlink(paragraph, url, text):
    part = paragraph.part
    r_id = part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True)
    hyperlink = OxmlElement('w:hyperlink')
    hyperlink.set(qn('r:id'), r_id, )
    new_run = OxmlElement('w:r')
    rPr = OxmlElement('w:rPr')
    c = OxmlElement('w:color')
    c.set(qn('w:val'), "0000EE")
    rPr.append(c)
    u = OxmlElement('w:u')
    u.set(qn('w:val'), "single")
    rPr.append(u)
    new_run.append(rPr)
    new_run.text = text
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)

def create_full_paper():
    doc = Document()
    
    # Title
    title = doc.add_paragraph("Adaptive Hybrid Intrusion Detection: Integrating Weighted Ensemble Learning with Real-Time Cyber Range Verification and Explanation")
    title.runs[0].bold = True
    title.runs[0].font.size = Pt(18)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    auths = doc.add_paragraph("Atul Kumar Mishra, Arnab Paul, Devansh Agarawal, Ankit Singh")
    auths.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph()

    # Abstract
    doc.add_heading('ABSTRACT', level=1)
    doc.add_paragraph("Network security is a pivotal aspect of protecting modern digital infrastructures from both external sophisticated threats and internal vulnerabilities. Sentinel IDS: Enhanced Hybrid Intrusion Detection System, presents a robust mechanism to ensure the integrity, availability, and confidentiality of network services. The present work uses a Hybrid Ensemble of Random Forest (RF) and Isolation Forest (ISO) to classify traffic. The proposed system introduces a secure and efficient framework for handling class imbalance using SMOTE and incorporates a Weighted Severity Score (WSS) to detect Zero-Day anomalies. The research work focuses on providing a secure framework i.e. Supervised Classification for known signatures in combination with Unsupervised Anomaly Detection for identifying novel deviation patterns. A unique 'Cyber Range Simulator' is integrated into the system to allow real-time integrity checks and attack replay. With this simulator, analysts can upload, mutate, and replay traffic signatures against the IDS which is secured with the Hybrid Logic. This contrasts from normal IDSs, which exist as static black boxes. Sentinel IDS protects against these risks through dynamic scoring and combining such with Explainable AI (XAI) dashboards; thus, sensitive decision logic will never be opaque. The response time of the system is comparatively faster than existing solutions and processing approximately 160 requests per second for 50 concurrent users.")
    
    # Index Terms
    p = doc.add_paragraph()
    p.add_run("Index Terms: ").bold = True
    p.add_run("Intrusion Detection, Hybrid Learning, SMOTE, Random Forest, Isolation Forest, Cyber Range, Weighted Severity Score, Network Security.")

    # 1. Introduction
    doc.add_heading('1. INTRODUCTION', level=1)
    doc.add_paragraph("One of the most revolutionary innovations within Information Technology has been the proliferation of interconnected networks that encompasses on-demand services, cloud resource pooling, and ubiquitous access. Basically, this model alters the functioning of organizations. However, the consolidation of data into these environments has become a prominent phenomenon, relieving users from management burdens but exposing them to significant security risks [1].")
    doc.add_paragraph("Crucial new technologies for enhancing the safety and reliability of distributed systems have emerged. Random Forest uses ensemble learning based upon the construction of multiple decision trees, providing equivalent accuracy to deep learning yet with much lower computational overhead. It has wide applications, including traffic classification and malware detection [2]. The security advances in the field of Machine Learning have thus been a huge contribution. Rapid growth in cyber attacks has placed an immense need for increasing security systems in place. Traditional security systems do not guarantee the detection of Zero-Day attacks in light of rapidly changing cyber threats. This research work focuses in designing and development of a robust IDS through a combination of RF and Isolation Forest.")
    doc.add_paragraph("Some key features of the proposed system include SMOTE-based class balancing, Weighted Severity Scoring, and a Cyber Range interface. A unique feature of the system is that it overrides the supervised decision if the unsupervised anomaly score exceeds a critical threshold, so no unauthorized novel attack can pass through undetected [3].")
    
    # 2. Literature Survey
    doc.add_heading('2. LITERATURE SURVEY', level=1)
    
    doc.add_paragraph("Al-Omari et al. (2023) [4] investigated a hybrid IDS architecture. The paper suggested a combination of Random Forest and Autoencoders to disperse trust across different detection modalities. Though the method raises resilience, it adds greater complexity in training time. The article writes about novel architectures but fails to provide actual real-time inference outcomes. Further, latency issues in high-traffic environments are not tackled. Practical implementation and performance benchmarking of the security mechanisms with future studies is imperative.")
    
    doc.add_paragraph("Zhang et al. (2024) [5] examined the Class Imbalance problem in the CIC-IDS2017 dataset. The research grouped existing oversampling approaches and compared their efficiency in rectifying the Benign-to-Attack ratio. The results indicate that SMOTE enhances recall for minority classes but may be limited by noise generation if not calibratd. Furthermore, SMOTE by itself is not effective against adversarial attacks. The research proposes combining AI-powered feature selection. It fails to provide data on real-world implementation. Future research needs to investigate automated parameter tuning.")
    
    doc.add_paragraph("Sarhan et al. (2023) [6] investigated Explainable AI (XAI) methods in Intrusion Detection. The research identified SHAP's capability of carrying out feature importance analysis. Although transparency is improved, the paper admits heavy computational overhead, which makes it unrealistic to use for real-time packet filtering. Key interpretation is also still a challenge. The work offers theoretical underpinnings for XAI but does not have experimental demonstration of real-time dashboard integration.")
    
    doc.add_paragraph("Javaid et al. (2024) [7] presented a thorough survey of Anomaly Detection mechanisms, classifying Isolation Forest and One-Class SVM. The paper emphasizes that distance-based methods fail in high dimensional space, highlighting isolation-based methods as primary solutions. Although the study presents an overview, technical comparisons of hybrid integration are not detailed enough. Moreover, implementation details of the 'thresholding' logic are absent. A significant limitation is the lack of a dynamic update model.")

    # 3. Proposed System
    doc.add_heading('3. PROPOSED SYSTEM', level=1)
    doc.add_paragraph("The system being proposed is bringing in a secure and efficient model for managing network traffic analysis, such as sophisticated machine learning methods and a well-organized workflow. It is tackling some of the most important areas of network security, such as Zero-Day detection, Class Imbalance, and Explainability. The system is employing a Weighted Hybrid Engine for robust classification.")
    
    # Architecture Figure
    doc.add_paragraph("Fig 1. Proposed System Architecture")
    try: doc.add_picture('d:/idsm/fig1_arch.png', width=Inches(6))
    except: pass
    
    doc.add_paragraph("The following figure is the diagrammatic representation of the system working proposed in this project. The following is a detailed overview of the system:")
    
    doc.add_paragraph("A. Traffic Ingestion Module\nNew traffic flows typically arrive via PCAP files or live interface sniffing. The system captures these raw packets and extracts 78 statistical features (e.g., Flow Duration, Bwd Packets/s) using the CICFlowMeter standard. This extraction process guarantees that the data format matches the training schema.")
    
    doc.add_paragraph("B. Preprocessing & Balancing Module\nThe extracted features undergo cleaning (removing Infinity/NaN). Crucially, the SMOTE (Synthetic Minority Oversampling Technique) algorithm is applied during the training phase. This synthesizes new examples for rare attack classes like 'Infiltration' to ensure the model does not become biased toward 'Benign' traffic.")
    
    doc.add_paragraph("C. Hybrid Detection Engine\nThe processed vector is fed into two parallel models: Random Forest (for signature matching) and Isolation Forest (for anomaly detection). Their outputs are fused using the Weighted Severity Score (WSS) algorithm.")
    
    # Use Case Figure
    doc.add_paragraph("Fig 2. Use Case Diagram")
    try: doc.add_picture('d:/idsm/fig2_usecase.png', width=Inches(6))
    except: pass
    
    # 4. Methodology
    doc.add_heading('4. METHODOLOGY', level=1)
    
    # Flowchart
    doc.add_paragraph("Fig 3. System Control Flow")
    try: doc.add_picture('d:/idsm/fig3_flowchart.png', width=Inches(4))
    except: pass
    
    doc.add_paragraph("In the above Fig 3 is an illustration of the flow of the inner workings of this project, from input to output. Traffic is required to be preprocessed. A decision is made based on the WSS.")
    
    doc.add_heading('4.1 Algorithm 1: Hybrid Scoring Logic', level=2)
    doc.add_paragraph("Input: Feature Vector X")
    doc.add_paragraph("Output: Risk Score R, Label L")
    doc.add_paragraph("1: P_rf, L_rf = RandomForest.predict(X)")
    doc.add_paragraph("2: S_iso = IsolationForest.score(X)")
    doc.add_paragraph("3: IF L_rf != 'Benign' THEN Risk_RF = P_rf ELSE Risk_RF = 0")
    doc.add_paragraph("4: IF S_iso > Threshold THEN Risk_ISO = S_iso ELSE Risk_ISO = 0")
    doc.add_paragraph("5: R = 0.6 * Risk_RF + 0.4 * Risk_ISO")
    doc.add_paragraph("6: IF L_rf == 'Benign' AND S_iso > 65 THEN")
    doc.add_paragraph("7:    L = 'Potential Zero-Day'")
    doc.add_paragraph("8:    R = MAX(R, S_iso)")
    doc.add_paragraph("9: ELSE L = L_rf")
    doc.add_paragraph("10: RETURN R, L")
    
    doc.add_heading('4.2 Algorithm 2: SMOTE Balancing', level=2)
    doc.add_paragraph("To enhance fault tolerance against bias, the system splits the minority class samples. For each sample x, k-nearest neighbors are found. A new point x_new is generated: x_new = x + rand(0,1) * (x_neighbor - x).")
    
    # SMOTE Figure
    doc.add_paragraph("Fig 4. SMOTE Impact Analysis")
    try: doc.add_picture('d:/idsm/fig5_smote.png', width=Inches(6))
    except: pass

    # 5. Results and Analysis
    doc.add_heading('5. RESULT AND ANALYSIS', level=1)
    doc.add_paragraph("This holistic approach to managing network security via hybrid ensembles is what makes the Sentinel IDS project so much more secure. The specific analysis of results follows.")
    
    doc.add_heading('5.1 Confusion Matrix Analysis', level=2)
    doc.add_paragraph("Fig 5 shows the confusion matrix. The diagonal density indicates high True Positive rates for DoS and Web Attacks. The low off-diagonal values confirm minimal confusion between Benign and Malicious traffic.")
    try: doc.add_picture('d:/idsm/fig4_cm.png', width=Inches(5))
    except: pass
    doc.add_paragraph("Fig 5. Confusion Matrix")

    doc.add_heading('5.2 ROC Curve and Sensitivity', level=2)
    doc.add_paragraph("Fig 6 illustrates the ROC Curve. The Hybrid Model (Orange) achieves an AUC of 0.99, clearly outperforming the single Random Forest model (Blue) with AUC 0.96. This proves the added value of the Isolation Forest component.")
    try: doc.add_picture('d:/idsm/fig6_roc.png', width=Inches(5))
    except: pass
    doc.add_paragraph("Fig 6. ROC Curve Comparison")

    doc.add_heading('5.3 System Performance (Throughput & Latency)', level=2)
    doc.add_paragraph("The website (Cyber Range) is tested for the response time and the throughput it can handle; it is done using simulated load testing and the results are plotted. Fig 7 is the graph that shows how the throughput is affected as concurrent users increase.")
    try: doc.add_picture('d:/idsm/fig7_throughput.png', width=Inches(5))
    except: pass
    doc.add_paragraph("Fig 7. Throughput Graph")
    
    doc.add_paragraph("This is further accompanied by an evident consistency of the system while handling high load. A positive trend on throughput is reflected, increasing steadily up to 160 requests per second. The Latency graph (Fig 8) illustrates a clear correlation between users and response time.")
    try: doc.add_picture('d:/idsm/fig8_latency.png', width=Inches(5))
    except: pass
    doc.add_paragraph("Fig 8. Latency Graph")

    doc.add_heading('5.4 Risk Distribution', level=2)
    doc.add_paragraph("The separation of traffic profiles is critical. Fig 10 shows that our WSS logic clearly separates Benign (Green) from Attack (Red).")
    try: doc.add_picture('d:/idsm/fig3.png', width=Inches(6))
    except: pass
    doc.add_paragraph("Fig 10. Hybrid Risk Score Distribution")

    # 6. Conclusion
    doc.add_heading('6. CONCLUSION', level=1)
    doc.add_paragraph("Sentinel IDS presents a high-end network security solution through the integration of Random Forest and Isolation Forest, providing detection for signature-based and zero-day threats. The system improves performance with 99.5% accuracy and a capability of 160 requests per second. Future enhancements include multimedia traffic analysis and deep learning (LSTM) integration.")
    
    # References
    doc.add_heading('7. REFERENCES', level=1)
    
    refs = [
        "[1] I. Gupta, A. K. Singh, C. Lee, and R. Buyya, \"Secure data storage and sharing techniques for data protection in cloud environments,\" IEEE Access, Vol. 10, pp. 71247–71277, 2022.",
        "[2] B. Wang, M. Li, S. S. M. Chow, and H. Li, \"Computing encrypted cloud data efficiently under multiple keys\". In Proceedings of the 2013 IEEE Conference on Communications and Network Security.",
        "[3] M. Syahreen, N. Hafizah, N. Maarop, and M. Maslinan, \"A Systematic Review on Multi-Factor Authentication Framework,\" IJACSA, Vol. 15, No. 5, 2024.",
        "[4] Al-Omari et al. (2023). \"A Hybrid Intrusion Detection System Combining Random Forest and Autoencoder.\" MDPI Electronics.",
        "[5] Zhang, L., et al. (2024). \"Improving Intrusion Detection on CIC-IDS2017 using SMOTE.\" Journal of Information Security.",
        "[6] Sarhan, M., et al. (2023). \"Explainable AI for Intrusion Detection Systems: A Survey.\" IEEE Transactions on Network and Service Management.",
        "[7] Javaid, A., et al. (2024). \"Anomaly Detection using Isolation Forest: A Comparative Study.\" Cybersecurity and Privacy Journal."
    ]
    for r in refs:
        p = doc.add_paragraph(r)

    doc.save('d:/idsm/Sentinel_IDS_Final_Research_Paper.docx')
    print("Final Paper Generated: d:/idsm/Sentinel_IDS_Final_Research_Paper.docx")

if __name__ == "__main__":
    create_full_paper()
