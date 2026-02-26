"""
Script 4: Feature Importance Analysis
Shows top 20 most important features for attack detection
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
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

# Sample and split
X_sample, _, y_sample, _ = train_test_split(X, y, train_size=0.3, random_state=42, stratify=y)
X_train, X_test, y_train, y_test = train_test_split(X_sample, y_sample, test_size=0.3, random_state=42, stratify=y_sample)

# SMOTE
smote = SMOTE(random_state=42, k_neighbors=3)
X_train_balanced, y_train_balanced = smote.fit_resample(X_train, y_train)

# Train model
print("Training model for feature importance...")
rf_model = RandomForestClassifier(n_estimators=100, max_depth=15, random_state=42, n_jobs=-1)
rf_model.fit(X_train_balanced, y_train_balanced)

# Get feature importance
feature_importance = pd.DataFrame({
    'feature': X.columns,
    'importance': rf_model.feature_importances_
}).sort_values('importance', ascending=False).head(20)

# Visualize
fig, ax = plt.subplots(figsize=(12, 10))

colors = plt.cm.viridis(np.linspace(0.3, 0.9, len(feature_importance)))

bars = ax.barh(range(len(feature_importance)), feature_importance['importance'], 
               color=colors, edgecolor='black', linewidth=1.2)

ax.set_yticks(range(len(feature_importance)))
ax.set_yticklabels(feature_importance['feature'], fontsize=10)
ax.invert_yaxis()
ax.set_xlabel('Importance Score', fontsize=13, fontweight='bold')
ax.set_title('Top 20 Feature Importance - Random Forest Model', fontsize=16, fontweight='bold', pad=15)
ax.grid(axis='x', alpha=0.3, linestyle='--')

# Add value labels
for bar, val in zip(bars, feature_importance['importance']):
    ax.text(val + 0.001, bar.get_y() + bar.get_height()/2,
            f'{val:.4f}', va='center', fontsize=9, fontweight='bold')

plt.tight_layout()
plt.savefig('d:/idsm/figures/04_feature_importance.png', dpi=300, bbox_inches='tight')
print("✅ Saved: 04_feature_importance.png")
plt.show()

# Print top features
print("\n" + "="*60)
print("TOP 20 IMPORTANT FEATURES")
print("="*60)
for idx, row in feature_importance.iterrows():
    print(f"{row['feature']:40s} {row['importance']:.6f}")
print("="*60)
