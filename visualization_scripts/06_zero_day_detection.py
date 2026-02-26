"""
Script 6: Zero-Day Detection Performance
Compares detection rates for known attacks vs novel/zero-day attacks
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.svm import OneClassSVM
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import accuracy_score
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

# Separate benign (class 0) and attacks
benign_mask = y_sample == 0
X_benign = X_sample[benign_mask]
X_attacks = X_sample[~benign_mask]
y_attacks = y_sample[~benign_mask]

# Split attacks into "known" (training) and "novel" (zero-day simulation)
unique_attacks = np.unique(y_attacks)
np.random.seed(42)
known_attacks = np.random.choice(unique_attacks, size=int(len(unique_attacks)*0.7), replace=False)
novel_attacks = [a for a in unique_attacks if a not in known_attacks]

print(f"Known attack types: {len(known_attacks)}")
print(f"Novel (zero-day) types: {len(novel_attacks)}")

# Create train/test splits
known_mask = np.isin(y_attacks, known_attacks)
X_known_attacks = X_attacks[known_mask]
y_known_attacks = y_attacks[known_mask]
X_novel_attacks = X_attacks[~known_mask]
y_novel_attacks = y_attacks[~known_mask]

# Train traditional Random Forest on known attacks
X_train_known = pd.concat([pd.DataFrame(X_benign[:int(len(X_benign)*0.7)]),
                           pd.DataFrame(X_known_attacks[:int(len(X_known_attacks)*0.7)])])
y_train_known = np.concatenate([np.zeros(int(len(X_benign)*0.7)),
                                y_known_attacks[:int(len(X_known_attacks)*0.7)]])

# SMOTE balancing
smote = SMOTE(random_state=42, k_neighbors=3)
X_train_balanced, y_train_balanced = smote.fit_resample(X_train_known, y_train_known)

print("\nTraining Random Forest (Known Attacks Only)...")
rf_model = RandomForestClassifier(n_estimators=100, max_depth=15, random_state=42, n_jobs=-1)
rf_model.fit(X_train_balanced, y_train_balanced)

# Test on known attacks
X_test_known = X_known_attacks[int(len(X_known_attacks)*0.7):]
y_test_known = y_known_attacks[int(len(X_known_attacks)*0.7):]
y_pred_known = rf_model.predict(X_test_known)
known_acc = accuracy_score(y_test_known >  0, y_pred_known > 0) * 100  # Binary: benign vs attack

print("\nTraining One-Class SVM (Zero-Day Detector - Benign Only)...")
ocsvm = OneClassSVM(kernel='rbf', gamma='auto', nu=0.05)
ocsvm.fit(X_benign[:int(len(X_benign)*0.7)])

# Test on novel attacks (zero-day)
y_pred_novel = ocsvm.predict(X_novel_attacks)
# -1 = anomaly (attack), 1 = normal
zero_day_detected = np.sum(y_pred_novel == -1)
zero_day_acc = (zero_day_detected / len(y_pred_novel)) * 100

print(f"Known Attack Detection: {known_acc:.2f}%")
print(f"Zero-Day Detection: {zero_day_acc:.2f}%")

# Visualization
fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 12))
fig.suptitle('Zero-Day Detection Performance Analysis', fontsize=18, fontweight='bold')

# 1. Detection Rate Comparison
categories = ['Known Attacks', 'Zero-Day\n(Novel)']
rates = [known_acc, zero_day_acc]
colors = ['#059669', '#7c3aed']

bars = ax1.bar(categories, rates, color=colors, edgecolor='black', linewidth=1.5, width=0.5)
ax1.set_ylabel('Detection Rate (%)', fontsize=12, fontweight='bold')
ax1.set_title('Detection Rate: Known vs Zero-Day Attacks', fontsize=14, fontweight='bold')
ax1.set_ylim(70, 100)
ax1.axhline(y=85, color='red', linestyle='--', label='85% Target', linewidth=2)
ax1.legend(fontsize=10)
for bar, val in zip(bars, rates):
    ax1.text(bar.get_x() + bar.get_width()/2, val + 1, f'{val:.1f}%',
             ha='center', fontsize=13, fontweight='bold')

# 2. Detection Method
methods = ['Random Forest\n(Supervised)', 'One-Class SVM\n(Novelty Detection)']
method_scores = [known_acc, zero_day_acc]
bars = ax2.barh(methods, method_scores, color=['#2563eb', '#d97706'], 
                edgecolor='black', linewidth=1.5)
ax2.set_xlabel('Accuracy (%)', fontsize=12, fontweight='bold')
ax2.set_title('Detection Methods Comparison', fontsize=14, fontweight='bold')
ax2.set_xlim(70, 100)
for bar, val in zip(bars, method_scores):
    ax2.text(val + 0.5, bar.get_y() + bar.get_height()/2, f'{val:.1f}%',
             va='center', fontsize=11, fontweight='bold')

# 3. Attack Type Distribution
attack_dist = {'Known\nAttacks': len(known_attacks),
               'Novel\n(Zero-Day)': len(novel_attacks)}
colors_pie = ['#059669', '#dc2626']
wedges, texts, autotexts = ax3.pie(attack_dist.values(), labels=attack_dist.keys(),
                                     autopct='%1.1f%%', colors=colors_pie,
                                     startangle=90, textprops={'fontsize': 11, 'fontweight': 'bold'})
ax3.set_title('Attack Type Distribution (Train/Test)', fontsize=14, fontweight='bold')

# 4. Zero-Day Stats
stats = {
    'Total Detections': zero_day_detected,
    'False Negatives': len(y_pred_novel) - zero_day_detected,
    'Detection Rate %': zero_day_acc,
    'Novel Attack Types': len(novel_attacks)
}

ax4.axis('off')
table_data = [[k, f'{v:.0f}' if not isinstance(v, float) else f'{v:.2f}%'] 
              for k, v in stats.items()]
table = ax4.table(cellText=table_data, colLabels=['Metric', 'Value'],
                  cellLoc='left', loc='center', colWidths=[0.6, 0.3])
table.auto_set_font_size(False)
table.set_fontsize(11)
table.scale(1, 2.5)
# Style header
for i in range(2):
    table[(0, i)].set_facecolor('#7c3aed')
    table[(0, i)].set_text_props(weight='bold', color='white')
ax4.set_title('Zero-Day Detection Statistics', fontsize=14, fontweight='bold', pad=20)

plt.tight_layout()
plt.savefig('d:/idsm/figures/06_zero_day_detection.png', dpi=300, bbox_inches='tight')
print("\n✅ Saved: 06_zero_day_detection.png")
plt.show()
