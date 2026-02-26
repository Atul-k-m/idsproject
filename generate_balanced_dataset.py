"""
SMOTE Balanced Dataset Generator for CIC-IDS2017 (Memory-Optimized)
Generates a single comprehensive CSV with all metrics for visualization
Uses chunked loading to avoid memory errors
"""

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
from imblearn.over_sampling import SMOTE
import glob
import warnings
warnings.filterwarnings('ignore')

print("="*70)
print("GENERATING SMOTE-BALANCED DATASET (Memory-Optimized)")
print("="*70)

# Load CSV files with sampling to reduce memory
csv_files = glob.glob('d:/idsm/data/MachineLearningCSV/MachineLearningCVE/*.csv')

print("\n1. Loading CIC-IDS2017 dataset with sampling...")
df_list = []
SAMPLE_FRAC = 0.05  # Use only 5% of each file

for file in csv_files:
    try:
        # Load file in chunks and sample
        chunks = []
        for chunk in pd.read_csv(file, encoding='latin-1', chunksize=50000):
            # Sample 5% of this chunk
            sampled_chunk = chunk.sample(frac=SAMPLE_FRAC, random_state=42)
            chunks.append(sampled_chunk)
        
        df_chunk = pd.concat(chunks, ignore_index=True)
        df_list.append(df_chunk)
        print(f"   [OK] Loaded & sampled: {file.split('/')[-1]} ({len(df_chunk):,} rows)")
    except Exception as e:
        print(f"   [X] Error: {file}: {e}")

# Combine all dataframes
df = pd.concat(df_list, ignore_index=True)
print(f"\n   Total samples: {len(df):,}")
print(f"   Total features: {len(df.columns)}")

# Clean column names
df.columns = df.columns.str.strip()

# Handle missing values
print("\n2. Preprocessing data...")
df = df.replace([np.inf, -np.inf], np.nan)
df = df.fillna(df.median(numeric_only=True))

# Get label column
label_col = df.columns[-1]
print(f"   Label column: '{label_col}'")

# Encode labels
le = LabelEncoder()
y = le.fit_transform(df[label_col])
X = df.drop(columns=[label_col]).select_dtypes(include=[np.number])

print(f"\n3. Attack Type Distribution (Before SMOTE):")
attack_counts_before = pd.Series(y).value_counts().sort_index()
for idx, count in attack_counts_before.items():
    if idx < len(le.classes_):
        print(f"   {le.classes_[idx]:30s}: {count:6,} ({count/len(y)*100:5.2f}%)")

# Filter out extremely rare classes (< 10 samples total)
print(f"\n3.5. Filtering rare classes...")
class_counts = np.bincount(y)
rare_classes = np.where(class_counts < 10)[0]
if len(rare_classes) > 0:
    print(f"   Removing {len(rare_classes)} rare classes with <10 samples")
    mask = ~np.isin(y, rare_classes)
    X = X[mask]
    y = y[mask]

# Split into train/test
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.3, random_state=42, stratify=y
)

print(f"\n4. Applying SMOTE balancing...")
print(f"   Before SMOTE: {len(X_train):,} samples")

# Determine k_neighbors based on smallest class
min_samples = min(np.bincount(y_train))
k_neighbors = max(1, min(5, min_samples - 1))

print(f"   Using k_neighbors={k_neighbors} (smallest class has {min_samples} samples)")

try:
    smote = SMOTE(random_state=42, k_neighbors=k_neighbors)
    X_train_balanced, y_train_balanced = smote.fit_resample(X_train, y_train)
except Exception as e:
    print(f"   SMOTE failed, using simple oversampling instead")
    # Fallback: simple random oversampling
    from imblearn.over_sampling import RandomOverSampler
    ros = RandomOverSampler(random_state=42)
    X_train_balanced, y_train_balanced = ros.fit_resample(X_train, y_train)

print(f"   After SMOTE:  {len(X_train_balanced):,} samples")

print(f"\n5. Attack Type Distribution (After SMOTE):")
attack_counts_after = pd.Series(y_train_balanced).value_counts().sort_index()
for idx, count in attack_counts_after.items():
    if idx < len(le.classes_):
        print(f"   {le.classes_[idx]:30s}: {count:6,} ({count/len(y_train_balanced)*100:5.2f}%)")

# Train models
print(f"\n6. Training models...")

# Random Forest
print("   Training Random Forest...")
rf_model = RandomForestClassifier(n_estimators=100, max_depth=15, random_state=42, n_jobs=-1)
rf_model.fit(X_train_balanced, y_train_balanced)
y_pred_rf = rf_model.predict(X_test)

# Isolation Forest
print("   Training Isolation Forest...")
iso_model = IsolationForest(contamination=0.1, random_state=42, n_jobs=-1)
iso_model.fit(X_train_balanced)
y_pred_iso_raw = iso_model.predict(X_test)

# Create datasets
print(f"\n7. Creating output datasets...")

# Balanced training data
balanced_df = pd.DataFrame(X_train_balanced, columns=X.columns)
balanced_df['Label_Encoded'] = y_train_balanced
balanced_df['Label_Name'] = [le.classes_[i] if i < len(le.classes_) else f'Class_{i}' for i in y_train_balanced]
balanced_df['Dataset'] = 'Train_Balanced'

# Test data with predictions
test_df = pd.DataFrame(X_test.values, columns=X.columns)
test_df['Label_Encoded'] = y_test
test_df['Label_Name'] = [le.classes_[i] if i < len(le.classes_) else f'Class_{i}' for i in y_test]
test_df['Dataset'] = 'Test'
test_df['RF_Prediction'] = y_pred_rf
test_df['RF_Prediction_Name'] = [le.classes_[i] if i < len(le.classes_) else f'Class_{i}' for i in y_pred_rf]
test_df['ISO_Prediction'] = y_pred_iso_raw

# Add RF probabilities and ISO scores
rf_proba = rf_model.predict_proba(X_test)
for i in range(min(rf_proba.shape[1], 16)):
    test_df[f'RF_Prob_Class_{i}'] = rf_proba[:, i]
test_df['RF_Confidence'] = np.max(rf_proba, axis=1)

iso_scores = iso_model.score_samples(X_test)
test_df['ISO_Anomaly_Score'] = iso_scores
test_df['ISO_Anomaly_Norm'] = (iso_scores - iso_scores.min()) / (iso_scores.max() - iso_scores.min())

# Combine
final_df = pd.concat([balanced_df, test_df], ignore_index=True)

# Save main dataset
output_file = 'd:/idsm/data/SMOTE_BALANCED_CIC_IDS_2017.csv'
final_df.to_csv(output_file, index=False)
print(f"\n   [OK] Saved: {output_file}")
print(f"   Rows: {len(final_df):,}, Columns: {len(final_df.columns)}")

# Save feature importance
feature_importance = pd.DataFrame({
    'Feature': X.columns,
    'Importance': rf_model.feature_importances_
}).sort_values('Importance', ascending=False)

feature_file = 'd:/idsm/data/FEATURE_IMPORTANCE.csv'
feature_importance.to_csv(feature_file, index=False)
print(f"   [OK] Saved: {feature_file}")

# Compute metrics
print(f"\n8. Computing metrics...")

acc = accuracy_score(y_test, y_pred_rf)
prec = precision_score(y_test, y_pred_rf, average='weighted', zero_division=0)
rec = recall_score(y_test, y_pred_rf, average='weighted', zero_division=0)
f1 = f1_score(y_test, y_pred_rf, average='weighted', zero_division=0)

metrics_data = [{
    'Model': 'Random_Forest',
    'Accuracy': acc,
    'Precision': prec,
    'Recall': rec,
    'F1_Score': f1
}]

# Per-class metrics
for i, class_name in enumerate(le.classes_):
    mask = y_test == i
    if np.sum(mask) > 0:
        y_true_class = y_test[mask]
        y_pred_class = y_pred_rf[mask]
        class_acc = accuracy_score(y_true_class, y_pred_class)
        class_f1 = f1_score(y_true_class == i, y_pred_class == i, zero_division=0)
        
        metrics_data.append({
            'Model': f'{class_name}',
            'Accuracy': class_acc,
            'Precision': 0,
            'Recall': 0,
            'F1_Score': class_f1
        })

metrics_df = pd.DataFrame(metrics_data)
metrics_file = 'd:/idsm/data/MODEL_METRICS.csv'
metrics_df.to_csv(metrics_file, index=False)
print(f"   [OK] Saved: {metrics_file}")

# Confusion matrix
cm = confusion_matrix(y_test, y_pred_rf)
labels = [le.classes_[i] if i < len(le.classes_) else f'Class_{i}' for i in range(len(cm))]
cm_df = pd.DataFrame(cm, index=[f'True_{c}' for c in labels], columns=[f'Pred_{c}' for c in labels])
cm_file = 'd:/idsm/data/CONFUSION_MATRIX.csv'
cm_df.to_csv(cm_file)
print(f"   [OK] Saved: {cm_file}")

print("\n" + "="*70)
print("DATASET GENERATION COMPLETE!")
print("="*70)
print(f"\nGenerated Files (in D:/idsm/data/):")
print(f"  1. SMOTE_BALANCED_CIC_IDS_2017.csv ({len(final_df):,} rows)")
print(f"  2. FEATURE_IMPORTANCE.csv ({len(feature_importance)} features)")
print(f"  3. MODEL_METRICS.csv")
print(f"  4. CONFUSION_MATRIX.csv")
print(f"\nOverall Accuracy: {acc*100:.2f}%")
print(f"F1-Score: {f1*100:.2f}%")
print("\nImport these CSVs into Google Sheets and use the formulas")
print("from SPREADSHEET_FORMULAS_GUIDE.md to create visualizations!")
print("="*70)
