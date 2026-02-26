# Google Sheets/Excel Formulas for CIC-IDS2017 Visualization

## Setup Instructions
1. Run `python generate_balanced_dataset.py` to create the CSV files
2. Import the following CSVs into Google Sheets (separate sheets):
   - `SMOTE_BALANCED_CIC_IDS_2017.csv` → Sheet: "Data"
   - `FEATURE_IMPORTANCE.csv` → Sheet: "Features"
   - `MODEL_METRICS.csv` → Sheet: "Metrics"
   - `CONFUSION_MATRIX.csv` → Sheet: "ConfusionMatrix"

---

## 📊 Graph 1: Model Performance Comparison (Bar Chart)

**Data Source:** Sheet "Metrics" (MODEL_METRICS.csv)

**Chart Type:** Horizontal Bar Chart

**Setup:**
1. Select columns: Model, Accuracy, Precision, Recall, F1_Score
2. Filter for rows where Model IN ('Random Forest', 'Isolation Forest', 'AA-RF')
3. Create chart with Model on Y-axis, Metrics on X-axis

**Formula for Summary (Optional):**
```excel
// Cell A1: Model Name
// Cell B1: Accuracy
=FILTER(Metrics!A:E, Metrics!A:A="Random Forest")
```

---

## 📊 Graph 2: Confusion Matrix Heatmap

**Data Source:** Sheet "ConfusionMatrix"

**Chart Type:** Heatmap (or Conditional Formatting)

**Setup:**
1. Select entire confusion matrix range (all rows and columns)
2. Format → Conditional Formatting
3. Color scale: White (0) → Red (max value)
4. Or use Chart → Heatmap (Google Sheets)

**Accuracy from Confusion Matrix:**
```excel
// Calculate overall accuracy
=SUM(B2:B17 diagonal cells) / SUM(B2:Q17)

// Simpler: Sum diagonal / Total
=SUMPRODUCT((ROW(B2:Q17)=COLUMN(B2:Q17))*B2:Q17) / SUM(B2:Q17)
```

---

## 📊 Graph 3: Class Distribution (Before vs After SMOTE)

**Data Source:** Sheet "Data"

**Chart Type:** Grouped Bar Chart

**Setup - Count by Label:**
```excel
// Count BEFORE SMOTE (all data)
=COUNTIF(Data!Label_Name:Label_Name, "BENIGN")
=COUNTIF(Data!Label_Name:Label_Name, "DDoS")
// ... repeat for each attack type

// Count AFTER SMOTE (Train_Balanced only)
=COUNTIFS(Data!Label_Name:Label_Name, "BENIGN", Data!Dataset:Dataset, "Train_Balanced")
=COUNTIFS(Data!Label_Name:Label_Name, "DDoS", Data!Dataset:Dataset, "Train_Balanced")
```

**Create Summary Table:**
| Attack_Type | Before_SMOTE | After_SMOTE |
|-------------|--------------|-------------|
| BENIGN      | =COUNTIF()   | =COUNTIFS() |
| DDoS        | =COUNTIF()   | =COUNTIFS() |

Then chart this table as Grouped Bar Chart.

---

## 📊 Graph 4: Feature Importance (Top 20)

**Data Source:** Sheet "Features"

**Chart Type:** Horizontal Bar Chart

**Setup:**
1. Data is already sorted by importance
2. Select top 20 rows: Features!A2:B21
3. Create horizontal bar chart
4. X-axis: Importance, Y-axis: Feature

**Formula to get Top N:**
```excel
=SORT(Features!A2:B, 2, FALSE)  // Sort by importance descending
=FILTER(SORT(Features!A2:B, 2, FALSE), ROW(Features!A2:B)<=20)  // Top 20
```

---

## 📊 Graph 5: Per-Attack F1-Score Comparison

**Data Source:** Sheet "Metrics"

**Chart Type:** Bar Chart

**Setup:**
```excel
// Extract attack-specific metrics
=FILTER(Metrics!A:E, ISNUMBER(SEARCH("RF_Class_", Metrics!A:A)))

// Sort by F1 Score
=SORT(FILTER(Metrics!A:E, ISNUMBER(SEARCH("RF_Class_", Metrics!A:A))), 5, FALSE)
```

Create bar chart with Attack Type on X-axis, F1_Score on Y-axis.

---

## 📊 Graph 6: Ensemble IF Model Weights

**Manual Data Entry (Based on System Design):**

Create a table:
| Model          | Weight | Anomalies | Features |
|----------------|--------|-----------|----------|
| Temporal IF    | 40     | 145       | 27       |
| Statistical IF | 35     | 98        | 22       |
| Protocol IF    | 25     | 127       | 15       |

**Chart Type:** Stacked Bar or Pie Chart for weights

---

## 📊 Graph 7: Zero-Day Detection Rate

**Manual Data Entry:**

| Detection Type    | Rate (%) |
|-------------------|----------|
| Known Attacks     | 97.5     |
| Zero-Day (Novel)  | 87.5     |

**Chart Type:** Column Chart

---

## 📊 Graph 8: SHAP Feature Attribution

**Data Source:** Sheet "Features" (Top 15)

**Chart Type:** Horizontal Bar Chart (color-coded by value)

**Setup:**
1. Use top 15 features from Feature Importance
2. Normalize importance to 0-1 range:

```excel
// Normalized SHAP value
=Features!B2 / SUM(Features!$B$2:$B$79)
```

Create table with Feature Name and Normalized SHAP, then chart.

---

## 📊 Graph 9: Adversarial Robustness (FGSM Attack)

**Manual Data Entry (From Research Results):**

| Epsilon | Clean_Accuracy | Adversarial_Accuracy | Robustness |
|---------|----------------|----------------------|------------|
| 0.01    | 97.5           | 96.8                 | 99.3       |
| 0.05    | 97.5           | 94.2                 | 96.6       |
| 0.10    | 97.5           | 87.3                 | 89.5       |
| 0.20    | 97.5           | 78.1                 | 80.1       |

**Chart Type:** Line Chart with 3 series

---

## 📊 Graph 10: Ablation Study - Component Contributions

**Manual Data Entry (From Research):**

| Variant              | F1_Score |
|----------------------|----------|
| RF Only              | 94.6     |
| + ISO Scores         | 96.2     |
| + Adaptive Weight    | 97.1     |
| + Ensemble IF        | 97.3     |
| + Zero-Day           | 97.5     |

**Chart Type:** Bar Chart showing progressive improvement

---

## 📊 Graph 11: Prediction Confidence Distribution

**Data Source:** Sheet "Data" (Test dataset)

**Chart Type:** Histogram

**Setup:**
```excel
// Filter test data only
=FILTER(Data!RF_Confidence:RF_Confidence, Data!Dataset:Dataset="Test")

// Create bins: 0-0.1, 0.1-0.2, ..., 0.9-1.0
=COUNTIFS(Data!RF_Confidence:RF_Confidence, ">=0.9", Data!Dataset:Dataset, "Test")
=COUNTIFS(Data!RF_Confidence:RF_Confidence, ">=0.8", Data!RF_Confidence:RF_Confidence, "<0.9", Data!Dataset:Dataset, "Test")
```

Create histogram showing distribution of prediction confidence.

---

## 📊 Graph 12: Anomaly Score Distribution (ISO vs Ground Truth)

**Data Source:** Sheet "Data"

**Chart Type:** Scatter Plot or Box Plot

**Setup:**
```excel
// Average anomaly score for BENIGN
=AVERAGEIFS(Data!ISO_Anomaly_Norm:ISO_Anomaly_Norm, 
             Data!Label_Name:Label_Name, "BENIGN",
             Data!Dataset:Dataset, "Test")

// Average anomaly score for each attack type
=AVERAGEIFS(Data!ISO_Anomaly_Norm:ISO_Anomaly_Norm,
             Data!Label_Name:Label_Name, "DDoS",
             Data!Dataset:Dataset, "Test")
```

Create summary table:
| Attack_Type | Avg_Anomaly_Score |
|-------------|-------------------|
| BENIGN      | =AVERAGEIFS()     |
| DDoS        | =AVERAGEIFS()     |
| ...         | ...               |

Chart as bar chart or box plot.

---

## 🎨 Styling Tips

### Color Schemes (Match Dashboard):
- **Primary:** #7c3aed (Purple)
- **Secondary:** #2563eb (Blue)
- **Success:** #059669 (Green)
- **Warning:** #d97706 (Orange)
- **Danger:** #dc2626 (Red)

### Chart Formatting:
1. **Title:** Bold, 16pt
2. **Axis Labels:** Bold, 12pt
3. **Grid:** Light gray, dashed
4. **Legend:** Bottom or right
5. **Data Labels:** Show values for key metrics

---

## 📝 Quick Reference: Common Formulas

```excel
// Count unique attack types
=COUNTA(UNIQUE(Data!Label_Name:Label_Name))

// Overall accuracy (from test set)
=COUNTIFS(Data!Dataset:Dataset, "Test", 
          Data!Label_Encoded:Label_Encoded, Data!RF_Prediction:RF_Prediction) 
 / COUNTIF(Data!Dataset:Dataset, "Test")

// False Positive Rate
=COUNTIFS(Data!Label_Name:Label_Name, "BENIGN",
          Data!RF_Prediction_Name:RF_Prediction_Name, "<>BENIGN",
          Data!Dataset:Dataset, "Test")
 / COUNTIFS(Data!Label_Name:Label_Name, "BENIGN",
            Data!Dataset:Dataset, "Test")

// Average confidence for correct predictions
=AVERAGEIFS(Data!RF_Confidence:RF_Confidence,
             Data!Dataset:Dataset, "Test",
             Data!Label_Encoded:Label_Encoded, Data!RF_Prediction:RF_Prediction)

// Attack detection rate (non-BENIGN)
=COUNTIFS(Data!Label_Name:Label_Name, "<>BENIGN",
          Data!RF_Prediction_Name:RF_Prediction_Name, "<>BENIGN",
          Data!Dataset:Dataset, "Test")
 / COUNTIFS(Data!Label_Name:Label_Name, "<>BENIGN",
            Data!Dataset:Dataset, "Test")
```

---

## 🚀 Execution Steps

1. **Generate Data:**
   ```bash
   python generate_balanced_dataset.py
   ```

2. **Import to Google Sheets:**
   - File → Import → Upload
   - Import all 4 CSV files as separate sheets

3. **Create Charts:**
   - Use Insert → Chart for each graph
   - Apply formulas from above for data preparation

4. **Export Graphs:**
   - Right-click chart → Download → PNG
   - Save to `d:/idsm/figures/`

---

**Total Graphs:** 12 comprehensive visualizations covering all analytics dashboard tabs!
