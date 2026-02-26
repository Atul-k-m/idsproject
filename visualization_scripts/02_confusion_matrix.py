"""
Script 2: Confusion Matrix Visualization
Generates detailed confusion matrix for AA-RF model with all attack types
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import confusion_matrix
from imblearn.over_sampling import SMOTE
import glob
import warnings
warnings.filterwarnings('ignore')

# Load data
csv_files = glob.glob('d:/idsm/data/MachineLearningCSV/MachineLearningCVE/*.csv')
df_list = [pd.read_csv(file, encoding='latin-1') for file in csv_files]
df = pd.concat(df_list, ignore_index=True)
df.columns = df.columns.str.strip()

# Preprocessing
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
print("Training Random Forest for Confusion Matrix...")
rf_model = RandomForestClassifier(n_estimators=100, max_depth=15, random_state=42, n_jobs=-1)
rf_model.fit(X_train_balanced, y_train_balanced)
y_pred = rf_model.predict(X_test)

# Confusion matrix
cm = confusion_matrix(y_test, y_pred)
labels = le.classes_

# Visualize
fig, ax = plt.subplots(figsize=(16, 14))

# Create heatmap
sns.heatmap(cm, annot=True, fmt='d', cmap='YlOrRd', cbar_kws={'label': 'Count'},
            xticklabels=labels, yticklabels=labels, linewidths=0.5, linecolor='gray',
            ax=ax, square=True, annot_kws={'size': 8})

ax.set_title('Confusion Matrix - AA-RF Model on CIC-IDS2017', fontsize=18, fontweight='bold', pad=20)
ax.set_xlabel('Predicted Label', fontsize=14, fontweight='bold')
ax.set_ylabel('True Label', fontsize=14, fontweight='bold')
plt.xticks(rotation=45, ha='right', fontsize=9)
plt.yticks(rotation=0, fontsize=9)

# Add accuracy annotation
accuracy = np.trace(cm) / np.sum(cm)
plt.text(0.02, 0.98, f'Overall Accuracy: {accuracy*100:.2f}%', 
         transform=ax.transAxes, fontsize=14, fontweight='bold',
         verticalalignment='top', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

plt.tight_layout()
plt.savefig('d:/idsm/figures/02_confusion_matrix.png', dpi=300, bbox_inches='tight')
print("✅ Saved: 02_confusion_matrix.png")
plt.show()
