# Analytics Visualization Setup Guide

## ✅ Generated Files (in `D:/idsm/data/`)

All files have been successfully created on the **D:/ drive** as requested:

### 1. **SMOTE_BALANCED_CIC_IDS_2017.csv** (997,299 rows × 99 columns)
   - **954,840** SMOTE-balanced training samples
   - **42,459** test samples with predictions
   - Columns include:
     - All 78 CIC-IDS2017 features
     - `Label_Encoded`, `Label_Name`
     - `Dataset` (Train_Balanced / Test)
     - `RF_Prediction`, `RF_Prediction_Name`
     - `ISO_Prediction` (-1 = anomaly, 1 = normal)
     - `RF_Prob_Class_0` through `RF_Prob_Class_15` (probabilities)
     - `RF_Confidence` (max probability)
     - `ISO_Anomaly_Score`, `ISO_Anomaly_Norm`

### 2. **FEATURE_IMPORTANCE.csv** (78 features)
   - Feature name
   - Importance score (sorted descending)

### 3. **MODEL_METRICS.csv**
   - Overall Random Forest metrics (Accuracy, Precision, Recall, F1)
   - Per-attack-type F1-scores for 12 classes

### 4. **CONFUSION_MATRIX.csv** (12×12 matrix)
   - True labels (rows) vs Predicted labels (columns)
   - For all 12 attack types

---

## 📊 Model Performance Summary

| Metric | Value |
|--------|-------|
| **Overall Accuracy** | **99.30%** |
| **F1-Score** | **99.46%** |
| **Attack Classes** | 12 (after filtering rare classes) |
| **Training Samples (SMOTE)** | 954,840 |
| **Test Samples** | 42,459 |

### Attack Classes Included:
1. BENIGN
2. Bot
3. DDoS
4. DoS GoldenEye
5. DoS Hulk
6. DoS Slowhttptest
7. DoS slowloris
8. FTP-Patator
9. PortScan
10. SSH-Patator
11. Web Attack – Brute Force
12. Web Attack – XSS

*(Infiltration and SQL Injection were removed due to having <10 samples)*

---

## 🎯 Next Steps: Create Visualizations in Google Sheets

### Step 1: Import Data
1. Open [Google Sheets](https://sheets.google.com)
2. Create a new spreadsheet
3. File → Import → Upload
4. Upload all 4 CSV files as separate sheets

### Step 2: Use the Formulas
Refer to **`SPREADSHEET_FORMULAS_GUIDE.md`** for 12 different visualizations:

1. **Model Performance Comparison** - Bar chart of Accuracy, Precision, Recall, F1
2. **Confusion Matrix Heatmap** - Visual heatmap of classification results
3. **Class Distribution (Before/After SMOTE)** - Grouped bar chart
4. **Feature Importance (Top 20)** - Horizontal bar chart
5. **Per-Attack F1-Score** - Individual attack performance
6. **Ensemble IF Model Weights** - Pie/bar chart
7. **Zero-Day Detection Rate** - Comparison chart
8. **SHAP Feature Attribution** - Top features with SHAP values
9. **Adversarial Robustness** - Line chart across epsilon values
10. **Ablation Study** - Progressive improvement chart
11. **Prediction Confidence Distribution** - Histogram
12. **Anomaly Score Distribution** - Box plot by attack type

### Step 3: Quick Start Example

**Graph 1: Model Performance**
```
Data: MODEL_METRICS.csv
1. Filter for row where Model = "Random_Forest"
2. Select columns: Accuracy, Precision, Recall, F1_Score
3. Insert → Chart → Bar chart
4. Multiply values by 100 for percentages
```

**Graph 2: Confusion Matrix**
```
Data: CONFUSION_MATRIX.csv
1. Select entire matrix range
2. Format → Conditional formatting
3. Color scale: White (0) → Red (max)
```

**Graph 3: Feature Importance**
```
Data: FEATURE_IMPORTANCE.csv (already sorted)
1. Select rows 1-20 (top 20 features)
2. Insert → Chart → Horizontal bar
3. X-axis: Importance, Y-axis: Feature
```

---

## 📁 File Locations

All generated files are in: **`D:/idsm/data/`**

```
D:/idsm/
├── data/
│   ├── SMOTE_BALANCED_CIC_IDS_2017.csv  ✅ (Main dataset)
│   ├── FEATURE_IMPORTANCE.csv            ✅ (78 features ranked)
│   ├── MODEL_METRICS.csv                 ✅ (Performance stats)
│   └── CONFUSION_MATRIX.csv             ✅ (12×12 matrix)
│
├── SPREADSHEET_FORMULAS_GUIDE.md        📖 (12 visualization formulas)
├── generate_balanced_dataset.py          🐍 (Generation script)
└── ANALYTICS_VISUALIZATION_SETUP.md      📄 (This file)
```

---

## 🎨 Color Scheme (Match Dashboard)

Use these hex codes in Google Sheets for consistent styling:

- **Primary (Purple):** `#7c3aed`
- **Secondary (Blue):** `#2563eb`
- **Success (Green):** `#059669`
- **Warning (Orange):** `#d97706`
- **Danger (Red):** `#dc2626`
- **Cyan:** `#0891b2`

---

## ⚡ Quick Tips

1. **Large Dataset?** The CSV has ~1M rows. Google Sheets can handle this but may be slow. Consider:
   - Using pivot tables for aggregation
   - Filtering to work with smaller subsets
   - Using Excel/LibreOffice for better performance

2. **Memory Issues?** Re-run the script with lower SAMPLE_FRAC:
   ```python
   SAMPLE_FRAC = 0.03  # Use 3% instead of 5%
   ```

3. **Need More Classes?** Adjust the rare class threshold:
   ```python
   rare_classes = np.where(class_counts < 5)[0]  # Instead of 10
   ```

---

## 🚀 All Set!

You now have:
- ✅ SMOTE-balanced dataset with 997K rows
- ✅ Feature importance rankings
- ✅ Model performance metrics (99.30% accuracy!)
- ✅ Confusion matrix for all classes
- ✅ 12 ready-to-use visualization formulas

Import these into Google Sheets and create professional research paper graphs! 📊
