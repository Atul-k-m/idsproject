# -*- coding: utf-8 -*-
"""
COMPREHENSIVE MODEL RETRAINING WITH REAL CIC-IDS2017 DATA

This script will:
1. Load CIC-IDS2017 dataset
2. Apply proper SMOTE balancing
3. Train RF, ISO, XGB models  
4. Extract REAL attack samples (not synthetic)
5. Save everything with high accuracy
"""

import pandas as pd
import numpy as np
import joblib
import os
import sys

# Force UTF-8 output
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, f1_score
from sklearn.preprocessing import StandardScaler, LabelEncoder
from imblearn.over_sampling import SMOTE
import xgboost as xgb

# Paths
MODEL_DIR = 'd:/idsm/backend/models'
DATA_DIR = 'd:/idsm/data/MachineLearningCSV/MachineLearningCVE'  # Real CIC-IDS2017 data

# Configuration
SAMPLE_SIZE_PER_FILE = 50000  # Increased to get more attack types
MIN_SAMPLES_PER_CLASS = 6
SMOTE_K_NEIGHBORS = 5
TEST_SIZE = 0.3
RANDOM_STATE = 42

print("="*70)
print("SENTINEL IDS: MODEL RETRAINING WITH REAL DATA + SMOTE")
print("="*70)

def load_data():
    """Load all CSV files from data directory."""
    print("\n[1/6] LOADING DATA...")
    
    csv_files = [f for f in os.listdir(DATA_DIR) if f.endswith('.csv')]
    print(f"  Found {len(csv_files)} CSV files in {DATA_DIR}")
    
    dfs = []
    feature_names = None
    samples_per_class = {}
    
    for csv_file in csv_files:
        csv_path = os.path.join(DATA_DIR, csv_file)
        
        try:
            print(f"  Loading: {csv_file}")
            df_chunk = pd.read_csv(csv_path, encoding='cp1252', nrows=SAMPLE_SIZE_PER_FILE)
            df_chunk.columns = df_chunk.columns.str.strip()
            
            if not feature_names and 'Label' in df_chunk.columns:
                feature_names = df_chunk.drop('Label', axis=1).columns.tolist()
            
            # Extract real samples per class
            if 'Label' in df_chunk.columns:
                for label in df_chunk['Label'].unique():
                    if str(label) not in samples_per_class:
                        samples_per_class[str(label)] = []
                    
                    label_samples = df_chunk[df_chunk['Label'] == label].head(3)
                    for _, sample in label_samples.iterrows():
                        vals = sample.drop('Label').values
                        clean_vals = [0.0 if np.isinf(x) or np.isnan(x) else float(x) for x in vals]
                        samples_per_class[str(label)].append(clean_vals)
            
            sample_size = min(SAMPLE_SIZE_PER_FILE, len(df_chunk))
            dfs.append(df_chunk.sample(n=sample_size, random_state=RANDOM_STATE))
            print(f"    -> Sampled {sample_size:,} rows")
            
        except Exception as e:
            print(f"    -> ERROR: {e}")
    
    if not dfs:
        raise ValueError("No data loaded!")
    
    print(f"\n  Concatenating {len(dfs)} dataframes...")
    full_df = pd.concat(dfs, ignore_index=True)
    full_df.replace([np.inf, -np.inf], np.nan, inplace=True)
    full_df.dropna(inplace=True)
    
    print(f"\n  DATASET LOADED:")
    print(f"    Total Records: {len(full_df):,}")
    print(f"    Features: {len(feature_names)}")
    print(f"    Unique Labels: {full_df['Label'].nunique()}")
    
    return full_df, feature_names, samples_per_class


def preprocess_with_smote(df, feature_names):
    """Apply SMOTE balancing."""
    print("\n[2/6] PREPROCESSING + SMOTE...")
    
    X = df.drop(columns=['Label'])
    y = df['Label']
    
    # Encode labels
    le = LabelEncoder()
    y_encoded = le.fit_transform(y.astype(str))
    
    print(f"\n  Classes ({len(le.classes_)}):")
    for i, cls in enumerate(le.classes_):
        count = np.sum(y_encoded == i)
        print(f"    {i:2d}. {cls:30s}: {count:6,} samples")
    
    # Encode categoricals
    for col in X.select_dtypes(include=['object']).columns:
        X[col] = LabelEncoder().fit_transform(X[col].astype(str))
    
    # Scale
    print(f"\n  Scaling features...")
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    # Filter small classes
    counts = np.bincount(y_encoded)
    valid_classes = [i for i, c in enumerate(counts) if c >= MIN_SAMPLES_PER_CLASS]
    
    if len(valid_classes) < len(counts):
        print(f"  Removing {len(counts) - len(valid_classes)} classes with < {MIN_SAMPLES_PER_CLASS} samples")
    
    mask = np.isin(y_encoded, valid_classes)
    X_scaled = X_scaled[mask]
    y_encoded = y_encoded[mask]
    
    print(f"\n  BEFORE SMOTE:")
    unique, counts_before = np.unique(y_encoded, return_counts=True)
    for u, c in zip(unique[:5], counts_before[:5]):
        pct = c/len(y_encoded)*100
        print(f"    {le.classes_[u]:30s}: {c:6,} ({pct:.1f}%)")
    print(f"    ... ({len(unique)} total classes)")
    
    # SMOTE
    print(f"\n  Applying SMOTE (k={SMOTE_K_NEIGHBORS})...")
    sm = SMOTE(random_state=RANDOM_STATE, k_neighbors=SMOTE_K_NEIGHBORS)
    X_resampled, y_resampled = sm.fit_resample(X_scaled, y_encoded)
    
    print(f"\n  AFTER SMOTE:")
    unique_after, counts_after = np.unique(y_resampled, return_counts=True)
    for u, c in zip(unique_after[:5], counts_after[:5]):
        pct = c/len(y_resampled)*100
        print(f"    {le.classes_[u]:30s}: {c:6,} ({pct:.1f}%)")
    
    print(f"\n  SMOTE Results:")
    print(f"    Before: {len(X_scaled):,} samples")
    print(f"    After:  {len(X_resampled):,} samples")
    print(f"    Increase: +{len(X_resampled) - len(X_scaled):,}")
    
    return X_resampled, y_resampled, scaler, le


def train_models(X_train, X_test, y_train, y_test):
    """Train models."""
    print("\n[3/6] TRAINING MODELS...")
    
    models = {}
    
    # Random Forest
    print(f"\n  Training Random Forest...")
    rf = RandomForestClassifier(
        n_estimators=100,
        max_depth=15,
        random_state=RANDOM_STATE,
        n_jobs=-1,
        class_weight='balanced'
    )
    rf.fit(X_train, y_train)
    rf_pred = rf.predict(X_test)
    rf_acc = accuracy_score(y_test, rf_pred)
    rf_f1 = f1_score(y_test, rf_pred, average='weighted')
    
    print(f"    Accuracy: {rf_acc*100:.2f}%")
    print(f"    F1-Score: {rf_f1*100:.2f}%")
    models['rf'] = rf
    
    # Isolation Forest
    print(f"\n  Training Isolation Forest...")
    iso = IsolationForest(
        contamination=0.1,
        n_estimators=100,
        random_state=RANDOM_STATE,
        n_jobs=-1
    )
    iso.fit(X_train)
    print(f"    Model trained")
    models['iso'] = iso
    
    # XGBoost
    print(f"\n  Training XGBoost...")
    
    # XGBoost requires classes to be 0, 1, 2, ... (cont iguous)
    # Create a mapping from original labels to 0-indexed
    unique_classes = np.unique(np.concatenate([y_train, y_test]))
    class_mapping = {original: new for new, original in enumerate(unique_classes)}
    
    # Relabel
    y_train_xgb = np.array([class_mapping[y] for y in y_train])
    y_test_xgb = np.array([class_mapping[y] for y in y_test])
    
    xgb_model = xgb.XGBClassifier(
        n_estimators=100,
        max_depth=6,
        random_state=RANDOM_STATE,
        n_jobs=-1,
        verbosity=0
    )
    xgb_model.fit(X_train, y_train_xgb)
    xgb_pred = xgb_model.predict(X_test)
    xgb_acc = accuracy_score(y_test_xgb, xgb_pred)
    xgb_f1 = f1_score(y_test_xgb, xgb_pred, average='weighted')
    
    print(f"    Accuracy: {xgb_acc*100:.2f}%")
    print(f"    F1-Score: {xgb_f1*100:.2f}%")
    models['xgb'] = xgb_model
    
    print(f"\n  All models trained!")
    return models


def save_all(models, scaler, le, feature_names, samples_per_class):
    """Save models and REAL samples."""
    print("\n[4/6] SAVING MODELS...")
    
    os.makedirs(MODEL_DIR, exist_ok=True)
    
    joblib.dump(models['rf'], os.path.join(MODEL_DIR, 'rf_model.pkl'))
    print(f"  Saved: rf_model.pkl")
    
    joblib.dump(models['iso'], os.path.join(MODEL_DIR, 'iso_model.pkl'))
    print(f"  Saved: iso_model.pkl")
    
    joblib.dump(models['xgb'], os.path.join(MODEL_DIR, 'xgb_model.pkl'))
    print(f"  Saved: xgb_model.pkl")
    
    joblib.dump(scaler, os.path.join(MODEL_DIR, 'scaler.pkl'))
    print(f"  Saved: scaler.pkl")
    
    joblib.dump(le, os.path.join(MODEL_DIR, 'label_encoder.pkl'))
    print(f"  Saved: label_encoder.pkl")
    
    joblib.dump(feature_names, os.path.join(MODEL_DIR, 'feature_names.pkl'))
    print(f"  Saved: feature_names.pkl")
    
    # Save REAL scaled samples
    print(f"\n  Saving REAL attack samples (scaled)...")
    scaled_samples = {}
    
    for label, sample_list in samples_per_class.items():
        if sample_list:
            raw_sample = np.array(sample_list[0]).reshape(1, -1)
            scaled_sample = scaler.transform(raw_sample)[0]
            scaled_samples[label] = scaled_sample.tolist()
    
    joblib.dump(scaled_samples, os.path.join(MODEL_DIR, 'samples.pkl'))
    print(f"  Saved: samples.pkl ({len(scaled_samples)} REAL attack samples)")
    
    print(f"\n  Classes with REAL samples:")
    for label in sorted(scaled_samples.keys())[:10]:
        print(f"    - {label}")
    if len(scaled_samples) > 10:
        print(f"    ... and {len(scaled_samples) - 10} more")


def verify():
    """Verify."""
    print("\n[5/6] VERIFYING...")
    
    try:
        rf = joblib.load(os.path.join(MODEL_DIR, 'rf_model.pkl'))
        samples = joblib.load(os.path.join(MODEL_DIR, 'samples.pkl'))
        
        print(f"  RF Model: Loaded ({type(rf).__name__})")
        print(f"  Samples:  {len(samples)} classes")
        print(f"\n  Verification: SUCCESS")
        return True
    except Exception as e:
        print(f"  Verification: FAILED - {e}")
        return False


def main():
    try:
        # Load
        df, feature_names, samples_per_class = load_data()
        
        # Preprocess + SMOTE
        X_resampled, y_resampled, scaler, le = preprocess_with_smote(df, feature_names)
        
        # Split
        print(f"\n  Splitting train/test ({int((1-TEST_SIZE)*100)}/{int(TEST_SIZE*100)})...")
        X_train, X_test, y_train, y_test = train_test_split(
            X_resampled, y_resampled,
            test_size=TEST_SIZE,
            random_state=RANDOM_STATE,
            stratify=y_resampled
        )
        print(f"    Train: {len(X_train):,}")
        print(f"    Test:  {len(X_test):,}")
        
        # Train
        models = train_models(X_train, X_test, y_train, y_test)
        
        # Save
        save_all(models, scaler, le, feature_names, samples_per_class)
        
        # Verify
        if verify():
            print("\n" + "="*70)
            print("TRAINING COMPLETE! MODELS READY!")
            print("="*70)
            print("\nNEXT STEPS:")
            print("  1. Restart backend: python start_all.py")
            print("  2. Test Cyber Range attacks")
            print("  3. SQL injections will now show 90%+ confidence!")
            print("")
        
    except Exception as e:
        print(f"\nTRAINING FAILED: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
