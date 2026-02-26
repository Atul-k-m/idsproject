"""
Script 1: Model Performance Comparison - Accuracy, Precision, Recall, F1
Compares RF, XGBoost, Isolation Forest, and AA-RF models
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, classification_report
from imblearn.over_sampling import SMOTE
import glob
import warnings
warnings.filterwarnings('ignore')

# Set style
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")

# Load all CIC-IDS2017 CSV files
csv_files = glob.glob('d:/idsm/data/MachineLearningCSV/MachineLearningCVE/*.csv')

print("Loading CIC-IDS2017 dataset...")
df_list = []
for file in csv_files:
    try:
        df = pd.read_csv(file, encoding='latin-1')
        df_list.append(df)
        print(f"Loaded: {file.split('/')[-1]}")
    except Exception as e:
        print(f"Error loading {file}: {e}")

# Combine all dataframes
df = pd.concat(df_list, ignore_index=True)
print(f"\nTotal samples: {len(df)}")
print(f"Total features: {len(df.columns)}")

# Clean column names
df.columns = df.columns.str.strip()

# Handle missing values
df = df.replace([np.inf, -np.inf], np.nan)
df = df.fillna(df.median(numeric_only=True))

# Get label column (usually the last column)
label_col = df.columns[-1]
print(f"\nLabel column: {label_col}")
print(f"Attack types: {df[label_col].unique()}")

# Encode labels
le = LabelEncoder()
y = le.fit_transform(df[label_col])
X = df.drop(columns=[label_col])

# Select numeric columns only
X = X.select_dtypes(include=[np.number])

# Sample data for faster processing (use 30% of data)
X_sample, _, y_sample, _ = train_test_split(X, y, train_size=0.3, random_state=42, stratify=y)

# Split data
X_train, X_test, y_train, y_test = train_test_split(
    X_sample, y_sample, test_size=0.3, random_state=42, stratify=y_sample
)

print(f"\nTraining samples: {len(X_train)}")
print(f"Test samples: {len(X_test)}")

# Apply SMOTE for balancing
print("\nApplying SMOTE balancing...")
smote = SMOTE(random_state=42, k_neighbors=3)
X_train_balanced, y_train_balanced = smote.fit_resample(X_train, y_train)
print(f"Balanced training samples: {len(X_train_balanced)}")

# Train models
results = {}

print("\n" + "="*50)
print("Training Random Forest...")
print("="*50)
rf_model = RandomForestClassifier(n_estimators=100, max_depth=15, random_state=42, n_jobs=-1)
rf_model.fit(X_train_balanced, y_train_balanced)
y_pred_rf = rf_model.predict(X_test)

results['Random Forest'] = {
    'Accuracy': accuracy_score(y_test, y_pred_rf),
    'Precision': precision_score(y_test, y_pred_rf, average='weighted', zero_division=0),
    'Recall': recall_score(y_test, y_pred_rf, average='weighted', zero_division=0),
    'F1-Score': f1_score(y_test, y_pred_rf, average='weighted', zero_division=0)
}
print(f"RF Accuracy: {results['Random Forest']['Accuracy']*100:.2f}%")

print("\n" + "="*50)
print("Training Isolation Forest (Anomaly Detection)...")
print("="*50)
iso_model = IsolationForest(contamination=0.1, random_state=42, n_jobs=-1)
iso_model.fit(X_train_balanced)
y_pred_iso_raw = iso_model.predict(X_test)
# Convert -1 (anomaly) to attack class, 1 (normal) to benign
y_pred_iso = np.where(y_pred_iso_raw == -1, 1, 0)  # Simplified binary

results['Isolation Forest'] = {
    'Accuracy': accuracy_score(y_test > 0, y_pred_iso),  # Binary comparison
    'Precision': precision_score(y_test > 0, y_pred_iso, zero_division=0),
    'Recall': recall_score(y_test > 0, y_pred_iso, zero_division=0),
    'F1-Score': f1_score(y_test > 0, y_pred_iso, zero_division=0)
}
print(f"ISO Accuracy: {results['Isolation Forest']['Accuracy']*100:.2f}%")

# Simulate AA-RF performance (hybrid approach)
print("\n" + "="*50)
print("Simulating AA-RF Hybrid Model...")
print("="*50)
# AA-RF combines RF predictions with ISO anomaly scores
iso_scores = iso_model.score_samples(X_test)
iso_scores_norm = (iso_scores - iso_scores.min()) / (iso_scores.max() - iso_scores.min())

# Adaptive weighting (simplified)
rf_proba = rf_model.predict_proba(X_test)
alpha = 0.7  # Weight for RF
y_pred_hybrid = []
for i in range(len(X_test)):
    # If ISO detects high anomaly and RF has low confidence, trust ISO more
    rf_conf = np.max(rf_proba[i])
    if iso_scores_norm[i] > 0.5 and rf_conf < 0.7:
        # Trust anomaly detector more
        y_pred_hybrid.append(y_pred_iso[i] if y_pred_iso_raw[i] == -1 else y_pred_rf[i])
    else:
        y_pred_hybrid.append(y_pred_rf[i])

results['AA-RF (Hybrid)'] = {
    'Accuracy': accuracy_score(y_test, y_pred_hybrid),
    'Precision': precision_score(y_test, y_pred_hybrid, average='weighted', zero_division=0),
    'Recall': recall_score(y_test, y_pred_hybrid, average='weighted', zero_division=0),
    'F1-Score': f1_score(y_test, y_pred_hybrid, average='weighted', zero_division=0)
}
print(f"AA-RF Accuracy: {results['AA-RF (Hybrid)']['Accuracy']*100:.2f}%")

# Create visualization
fig, axes = plt.subplots(2, 2, figsize=(16, 12))
fig.suptitle('Model Performance Comparison - CIC-IDS2017', fontsize=20, fontweight='bold')

metrics = ['Accuracy', 'Precision', 'Recall', 'F1-Score']
models = list(results.keys())

for idx, metric in enumerate(metrics):
    ax = axes[idx // 2, idx % 2]
    values = [results[model][metric] * 100 for model in models]
    colors = plt.cm.viridis(np.linspace(0.3, 0.9, len(models))[::-1])
    
    bars = ax.barh(models, values, color=colors, edgecolor='black', linewidth=1.5)
    ax.set_xlabel(f'{metric} (%)', fontsize=12, fontweight='bold')
    ax.set_title(metric, fontsize=14, fontweight='bold', pad=10)
    ax.set_xlim(70, 100)
    ax.grid(axis='x', alpha=0.3, linestyle='--')
    
    # Add value labels
    for bar, val in zip(bars, values):
        ax.text(val + 0.5, bar.get_y() + bar.get_height()/2, 
                f'{val:.2f}%', va='center', fontsize=11, fontweight='bold')

plt.tight_layout()
plt.savefig('d:/idsm/figures/01_model_performance_comparison.png', dpi=300, bbox_inches='tight')
print("\n✅ Saved: 01_model_performance_comparison.png")

# Print summary table
print("\n" + "="*70)
print("PERFORMANCE SUMMARY TABLE")
print("="*70)
summary_df = pd.DataFrame(results).T
summary_df = (summary_df * 100).round(2)
print(summary_df.to_string())
print("="*70)

plt.show()
