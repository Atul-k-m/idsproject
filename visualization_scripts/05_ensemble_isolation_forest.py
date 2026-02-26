"""
Script 5: Ensemble Isolation Forest - Model Contributions
Shows weights and performance of Temporal, Statistical, and Protocol IF models
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import LabelEncoder
from imblearn.over_sampling import SMOTE
import glob
import warnings
warnings.filterwarnings('ignore')

# Load data
csv_files = glob.glob('d:/idsm/data/MachineLearningCSV/MachineLearningCVE/*.csv')
df_list = [pd.read_csv(file, encoding='latin-1') for file in csv_files]
df = pd.concat(df_list, ignore_index=True)
df.columns = df.columns.str.strip()

df = df.replace([np.inf, -np.inf], np.nan)
df = df.fillna(df.median(numeric_only=True))

label_col = df.columns[-1]
le = LabelEncoder()
y = le.fit_transform(df[label_col])
X = df.drop(columns=[label_col]).select_dtypes(include=[np.number])

# Sample data
X_sample, _, y_sample, _ = train_test_split(X, y, train_size=0.2, random_state=42, stratify=y)
X_train, X_test, y_train, y_test = train_test_split(X_sample, y_sample, test_size=0.3, random_state=42, stratify=y_sample)

# Define feature groups (based on CIC-IDS2017 features)
all_features = X.columns.tolist()

# Categorize features
temporal_keywords = ['duration', 'iat', 'time', 'active', 'idle', 'rate', 'bps', 'pps']
protocol_keywords = ['flag', 'syn', 'fin', 'rst', 'psh', 'ack', 'urg', 'ece', 'cwr', 'header', 'window']
statistical_keywords = ['len', 'length', 'packet', 'byte', 'count', 'mean', 'std', 'max', 'min', 'var']

temporal_features = [f for f in all_features if any(kw in f.lower() for kw in temporal_keywords)][:27]
protocol_features = [f for f in all_features if any(kw in f.lower() for kw in protocol_keywords)][:15]
statistical_features = [f for f in all_features if any(kw in f.lower() for kw in statistical_keywords)][:22]

print(f"Temporal features: {len(temporal_features)}")
print(f"Protocol features: {len(protocol_features)}")
print(f"Statistical features: {len(statistical_features)}")

# Train specialized Isolation Forest models
results = {}

print("\nTraining Temporal IF...")
temp_iso = IsolationForest(contamination=0.1, random_state=42, n_jobs=-1)
temp_iso.fit(X_train[temporal_features])
temp_scores = temp_iso.predict(X_test[temporal_features])
temp_anomalies = np.sum(temp_scores == -1)
results['Temporal IF'] = {'weight': 0.40, 'anomalies': temp_anomalies, 'features': len(temporal_features)}

print("Training Statistical IF...")
stat_iso = IsolationForest(contamination=0.1, random_state=42, n_jobs=-1)
stat_iso.fit(X_train[statistical_features])
stat_scores = stat_iso.predict(X_test[statistical_features])
stat_anomalies = np.sum(stat_scores == -1)
results['Statistical IF'] = {'weight': 0.35, 'anomalies': stat_anomalies, 'features': len(statistical_features)}

print("Training Protocol IF...")
prot_iso = IsolationForest(contamination=0.1, random_state=42, n_jobs=-1)
prot_iso.fit(X_train[protocol_features])
prot_scores = prot_iso.predict(X_test[protocol_features])
prot_anomalies = np.sum(prot_scores == -1)
results['Protocol IF'] = {'weight': 0.25, 'anomalies': prot_anomalies, 'features': len(protocol_features)}

# Create visualization
fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 12))
fig.suptitle('Ensemble Isolation Forest - Multi-Level Anomaly Detection', fontsize=18, fontweight='bold')

# 1. Model Weights
models = list(results.keys())
weights = [results[m]['weight'] * 100 for m in models]
colors_weights = ['#7c3aed', '#2563eb', '#059669']

bars = ax1.barh(models, weights, color=colors_weights, edgecolor='black', linewidth=1.5)
ax1.set_xlabel('Weight (%)', fontsize=12, fontweight='bold')
ax1.set_title('Ensemble Model Weights', fontsize=14, fontweight='bold')
ax1.set_xlim(0, 50)
for bar, val in zip(bars, weights):
    ax1.text(val + 1, bar.get_y() + bar.get_height()/2, f'{val:.0f}%', 
             va='center', fontsize=12, fontweight='bold')

# 2. Anomalies Detected
anomalies = [results[m]['anomalies'] for m in models]
bars = ax2.bar(models, anomalies, color=colors_weights, edgecolor='black', linewidth=1.5)
ax2.set_ylabel('Anomalies Detected', fontsize=12, fontweight='bold')
ax2.set_title('Anomalies Detected by Each Model', fontsize=14, fontweight='bold')
ax2.tick_params(axis='x', rotation=15)
for bar, val in zip(bars, anomalies):
    ax2.text(bar.get_x() + bar.get_width()/2, val + 2, str(val),
             ha='center', fontsize=11, fontweight='bold')

# 3. Feature Count
feature_counts = [results[m]['features'] for m in models]
bars = ax3.bar(models, feature_counts, color=colors_weights, edgecolor='black', linewidth=1.5)
ax3.set_ylabel('Number of Features', fontsize=12, fontweight='bold')
ax3.set_title('Feature Count per Model', fontsize=14, fontweight='bold')
ax3.tick_params(axis='x', rotation=15)
for bar, val in zip(bars, feature_counts):
    ax3.text(bar.get_x() + bar.get_width()/2, val + 0.5, str(val),
             ha='center', fontsize=11, fontweight='bold')

# 4. Weighted Contribution
contribution = [weights[i] * anomalies[i] / 100 for i in range(len(models))]
bars = ax4.barh(models, contribution, color=colors_weights, edgecolor='black', linewidth=1.5)
ax4.set_xlabel('Weighted Anomaly Contribution', fontsize=12, fontweight='bold')
ax4.set_title('Overall Contribution to Ensemble', fontsize=14, fontweight='bold')
for bar, val in zip(bars, contribution):
    ax4.text(val + 0.5, bar.get_y() + bar.get_height()/2, f'{val:.1f}',
             va='center', fontsize=11, fontweight='bold')

plt.tight_layout()
plt.savefig('d:/idsm/figures/05_ensemble_isolation_forest.png', dpi=300, bbox_inches='tight')
print("\n✅ Saved: 05_ensemble_isolation_forest.png")
plt.show()
