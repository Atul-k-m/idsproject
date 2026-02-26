"""
Script 3: ROC Curves - Multi-Class One-vs-Rest
Generates ROC curves for all attack classes with AUC scores
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder, label_binarize
from sklearn.metrics import roc_curve, auc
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

# Sample and split
X_sample, _, y_sample, _ = train_test_split(X, y, train_size=0.3, random_state=42, stratify=y)
X_train, X_test, y_train, y_test = train_test_split(X_sample, y_sample, test_size=0.3, random_state=42, stratify=y_sample)

# SMOTE
smote = SMOTE(random_state=42, k_neighbors=3)
X_train_balanced, y_train_balanced = smote.fit_resample(X_train, y_train)

# Train model
print("Training model for ROC curves...")
rf_model = RandomForestClassifier(n_estimators=100, max_depth=15, random_state=42, n_jobs=-1)
rf_model.fit(X_train_balanced, y_train_balanced)

# Get probability predictions
y_score = rf_model.predict_proba(X_test)

# Binarize labels for One-vs-Rest
n_classes = len(le.classes_)
y_test_bin = label_binarize(y_test, classes=range(n_classes))

# Compute ROC curve and AUC for each class
fpr = dict()
tpr = dict()
roc_auc = dict()

for i in range(min(n_classes, 10)):  # Limit to 10 classes for readability
    fpr[i], tpr[i], _ = roc_curve(y_test_bin[:, i], y_score[:, i])
    roc_auc[i] = auc(fpr[i], tpr[i])

# Plot
fig, ax = plt.subplots(figsize=(14, 10))

colors = plt.cm.tab10(np.linspace(0, 1, min(n_classes, 10)))

for i, color in zip(range(min(n_classes, 10)), colors):
    label_name = le.classes_[i] if len(le.classes_[i]) < 20 else le.classes_[i][:17] + '...'
    ax.plot(fpr[i], tpr[i], color=color, lw=2.5,
            label=f'{label_name} (AUC = {roc_auc[i]:.3f})')

# Diagonal line
ax.plot([0, 1], [0, 1], 'k--', lw=2, label='Random Classifier (AUC = 0.5)')

ax.set_xlim([0.0, 1.0])
ax.set_ylim([0.0, 1.05])
ax.set_xlabel('False Positive Rate', fontsize=13, fontweight='bold')
ax.set_ylabel('True Positive Rate', fontsize=13, fontweight='bold')
ax.set_title('ROC Curves - Multi-Class One-vs-Rest (CIC-IDS2017)', fontsize=16, fontweight='bold', pad=15)
ax.legend(loc="lower right", fontsize=10, framealpha=0.95)
ax.grid(alpha=0.3, linestyle='--')

# Calculate macro-average
avg_auc = np.mean(list(roc_auc.values()))
ax.text(0.6, 0.2, f'Macro-Average AUC: {avg_auc:.3f}', fontsize=12, fontweight='bold',
        bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.8))

plt.tight_layout()
plt.savefig('d:/idsm/figures/03_roc_curves.png', dpi=300, bbox_inches='tight')
print("✅ Saved: 03_roc_curves.png")
plt.show()
