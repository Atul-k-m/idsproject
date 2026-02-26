"""
Model Engine V6 - Production Grade Analytics
Based on best practices from:
- github.com/noushinpervez/Intrusion-Detection-CICIDS2017
- sklearn-evaluation patterns
- CIC-IDS2017 standard evaluation methodology

Features:
- ROC Curve with AUC
- Learning Curves
- Feature Importance
- Comprehensive Confusion Matrix
- Multi-model comparison
"""

import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.model_selection import train_test_split, cross_val_score, learning_curve
from sklearn.metrics import (
    accuracy_score, f1_score, precision_score, recall_score,
    classification_report, confusion_matrix, roc_curve, auc,
    precision_recall_curve
)
from sklearn.preprocessing import StandardScaler, LabelEncoder, label_binarize
from sklearn.decomposition import PCA
from imblearn.over_sampling import SMOTE
import os
import joblib
import glob
import random
import sys

# Force unbuffered output for real-time logging
print = lambda *args, **kwargs: (sys.stdout.write(' '.join(map(str, args)) + '\n'), sys.stdout.flush())

# Constants
MODEL_DIR = os.path.join(os.path.dirname(__file__), 'models')
DATA_DIR = os.path.join(os.path.dirname(__file__), '../data/MachineLearningCSV/MachineLearningCVE')

trained_models = {
    'models': {},
    'scaler': None,
    'metrics': {},
    'samples': {},
    'feature_names': [],
    'label_encoder': None
}

def get_model_path(name):
    return os.path.join(MODEL_DIR, f"{name}.pkl")


def load_data_cic():
    """Load CIC-IDS2017 dataset with comprehensive logging."""
    print("[ENGINE] ========================================")
    print("[ENGINE] STARTING DATA LOAD PIPELINE")
    print("[ENGINE] ========================================")
    
    if not os.path.exists(DATA_DIR):
        print(f"[ENGINE] ERROR: Directory not found: {DATA_DIR}")
        return None
    
    csv_files = glob.glob(os.path.join(DATA_DIR, "*.csv"))
    if not csv_files:
        print(f"[ENGINE] ERROR: No CSV files in {DATA_DIR}")
        return None
    
    print(f"[ENGINE] Found {len(csv_files)} CSV files")
    
    dfs = []
    samples_cache = {}
    feature_names = []
    total_rows = 0

    for idx, f in enumerate(csv_files):
        fname = os.path.basename(f)
        print(f"[ENGINE] [{idx+1}/{len(csv_files)}] Loading: {fname}")
        try:
            df_chunk = pd.read_csv(f, nrows=25000, encoding='cp1252')
            df_chunk.columns = df_chunk.columns.str.strip()
            rows_loaded = len(df_chunk)
            total_rows += rows_loaded
            
            if not feature_names and 'Label' in df_chunk.columns:
                feature_names = df_chunk.drop('Label', axis=1).columns.tolist()
            
            # Cache samples per class
            if 'Label' in df_chunk.columns:
                for label in df_chunk['Label'].unique():
                    if str(label) not in samples_cache:
                        sample = df_chunk[df_chunk['Label'] == label].iloc[0]
                        vals = sample.drop('Label').values
                        samples_cache[str(label)] = [0.0 if np.isinf(x) or np.isnan(x) else float(x) for x in vals]
            
            # Sample for training
            sample_size = min(3000, len(df_chunk))
            dfs.append(df_chunk.sample(n=sample_size, random_state=42))
            print(f"[ENGINE]     -> Loaded {rows_loaded} rows, sampled {sample_size}")
            
        except Exception as e:
            print(f"[ENGINE]     -> FAILED: {e}")
    
    if not dfs:
        print("[ENGINE] ERROR: No data loaded!")
        return None
    
    print(f"[ENGINE] Concatenating {len(dfs)} chunks...")
    full_df = pd.concat(dfs, ignore_index=True)
    full_df.replace([np.inf, -np.inf], np.nan, inplace=True)
    full_df.dropna(inplace=True)
    
    print(f"[ENGINE] ========================================")
    print(f"[ENGINE] TOTAL RECORDS: {len(full_df):,}")
    print(f"[ENGINE] UNIQUE LABELS: {full_df['Label'].nunique()}")
    print(f"[ENGINE] FEATURES: {len(feature_names)}")
    print(f"[ENGINE] ========================================")
    
    trained_models['samples'] = samples_cache
    trained_models['feature_names'] = feature_names
    return full_df


def preprocess_and_split(df):
    """Preprocess data with SMOTE balancing."""
    print("[ENGINE] PREPROCESSING...")
    
    target_col = 'Label' if 'Label' in df.columns else df.columns[-1]
    X = df.drop(columns=[target_col])
    y = df[target_col]
    
    # Encode labels
    le = LabelEncoder()
    y_encoded = le.fit_transform(y.astype(str))
    trained_models['label_encoder'] = le
    
    print(f"[ENGINE] Classes found: {list(le.classes_)}")
    
    # Encode categorical features
    for col in X.select_dtypes(include=['object']).columns:
        X[col] = LabelEncoder().fit_transform(X[col].astype(str))
    
    # Scale
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    trained_models['scaler'] = scaler
    
    # Remove classes with too few samples for SMOTE
    counts = np.bincount(y_encoded)
    valid_classes = [i for i, c in enumerate(counts) if c >= 2]
    mask = np.isin(y_encoded, valid_classes)
    X_scaled = X_scaled[mask]
    y_encoded = y_encoded[mask]
    
    print(f"[ENGINE] After filtering: {len(X_scaled):,} samples")
    
    # SMOTE
    print("[ENGINE] Applying SMOTE resampling...")
    sm = SMOTE(random_state=42, k_neighbors=1)
    X_res, y_res = sm.fit_resample(X_scaled, y_encoded)
    print(f"[ENGINE] After SMOTE: {len(X_res):,} samples")
    
    # Split
    print("[ENGINE] Splitting train/test (70/30)...")
    X_train, X_test, y_train, y_test = train_test_split(
        X_res, y_res, test_size=0.3, random_state=42, stratify=y_res
    )
    
    print(f"[ENGINE] Train: {len(X_train):,} | Test: {len(X_test):,}")
    
    return X_train, X_test, y_train, y_test, scaler


def calculate_roc_data(y_true, y_proba, classes):
    """Calculate ROC curve data for multiclass."""
    n_classes = len(classes)
    y_bin = label_binarize(y_true, classes=range(n_classes))
    
    roc_data = []
    for i in range(n_classes):
        if y_bin[:, i].sum() > 0:  # Only if class exists in test
            fpr, tpr, _ = roc_curve(y_bin[:, i], y_proba[:, i])
            roc_auc = auc(fpr, tpr)
            # Downsample for JSON
            step = max(1, len(fpr) // 50)
            roc_data.append({
                'class': str(classes[i]),
                'auc': round(roc_auc, 4),
                'fpr': [round(x, 4) for x in fpr[::step].tolist()],
                'tpr': [round(x, 4) for x in tpr[::step].tolist()]
            })
    return roc_data


def calculate_learning_curve_data(model, X, y):
    """Calculate learning curve for visualization."""
    print("[ENGINE] Calculating learning curve...")
    train_sizes = np.linspace(0.1, 1.0, 8)
    
    train_sizes_abs, train_scores, test_scores = learning_curve(
        model, X[:5000], y[:5000],  # Limit for speed
        train_sizes=train_sizes,
        cv=3,
        n_jobs=-1,
        scoring='accuracy'
    )
    
    return {
        'train_sizes': train_sizes_abs.tolist(),
        'train_mean': [round(x, 4) for x in train_scores.mean(axis=1).tolist()],
        'train_std': [round(x, 4) for x in train_scores.std(axis=1).tolist()],
        'test_mean': [round(x, 4) for x in test_scores.mean(axis=1).tolist()],
        'test_std': [round(x, 4) for x in test_scores.std(axis=1).tolist()]
    }


def train_all_models(force=False):
    """Main training pipeline with comprehensive analytics."""
    print("\n" + "="*60)
    print("[ENGINE] SENTINEL IDS - MODEL TRAINING PIPELINE V6")
    print("="*60 + "\n")
    
    # Try loading from cache first
    if not force and load_persisted_models():
        print("[ENGINE] Loaded models from cache")
        return trained_models['metrics']
    
    # Load data
    df = load_data_cic()
    if df is None:
        return {'error': 'No data available'}
    
    # Preprocess
    X_train, X_test, y_train, y_test, scaler = preprocess_and_split(df)
    le = trained_models['label_encoder']
    classes = le.classes_
    
    # ==========================================
    # 1. RANDOM FOREST TRAINING
    # ==========================================
    print("\n[ENGINE] TRAINING RANDOM FOREST...")
    rf = RandomForestClassifier(
        n_estimators=100,
        max_depth=15,
        random_state=42,
        n_jobs=-1,
        class_weight='balanced'
    )
    rf.fit(X_train, y_train)
    trained_models['models']['rf'] = rf
    
    rf_preds = rf.predict(X_test)
    rf_proba = rf.predict_proba(X_test)
    
    rf_accuracy = accuracy_score(y_test, rf_preds)
    rf_f1 = f1_score(y_test, rf_preds, average='weighted')
    rf_precision = precision_score(y_test, rf_preds, average='weighted', zero_division=0)
    rf_recall = recall_score(y_test, rf_preds, average='weighted', zero_division=0)
    
    print(f"[ENGINE] RF Accuracy: {rf_accuracy:.4f}")
    print(f"[ENGINE] RF F1-Score: {rf_f1:.4f}")
    
    # ==========================================
    # 2. ISOLATION FOREST TRAINING
    # ==========================================
    print("\n[ENGINE] TRAINING ISOLATION FOREST...")
    iso = IsolationForest(contamination=0.1, random_state=42, n_jobs=-1)
    iso.fit(X_train)
    trained_models['models']['iso'] = iso
    
    iso_scores = iso.decision_function(X_test)
    iso_preds = iso.predict(X_test)
    outlier_count = int((iso_preds == -1).sum())
    
    print(f"[ENGINE] ISO Detected Outliers: {outlier_count} / {len(X_test)}")
    
    # ==========================================
    # 2.5 AA-RF TRAINING (NOVEL ALGORITHM)
    # ==========================================
    print("\n[ENGINE] TRAINING AA-RF (Novel Hybrid Algorithm)...")
    try:
        from aa_rf_integration import train_aa_rf
        aa_rf = train_aa_rf(X_train, y_train, le, scaler)
        trained_models['models']['aa_rf'] = aa_rf
        print("[ENGINE] AA-RF Training Complete!")
    except Exception as e:
        print(f"[ENGINE] AA-RF Training Skipped: {e}")
    
    # ==========================================
    # 3. XGBOOST BENCHMARK
    # ==========================================
    print("\n[ENGINE] TRAINING XGBOOST (Benchmark)...")
    from xgboost import XGBClassifier
    xgb = XGBClassifier(
        use_label_encoder=False,
        eval_metric='mlogloss',
        n_jobs=-1,
        random_state=42
    )
    xgb.fit(X_train, y_train)
    xgb_preds = xgb.predict(X_test)
    xgb_accuracy = accuracy_score(y_test, xgb_preds)
    xgb_f1 = f1_score(y_test, xgb_preds, average='weighted')
    
    print(f"[ENGINE] XGB Accuracy: {xgb_accuracy:.4f}")
    
    # ==========================================
    # 4. COMPUTE ANALYTICS
    # ==========================================
    print("\n[ENGINE] COMPUTING ANALYTICS...")
    
    # 4a. Confusion Matrix
    cm = confusion_matrix(y_test, rf_preds)
    cm_labels = [str(c) for c in le.inverse_transform(sorted(list(set(y_test) | set(rf_preds))))]
    
    # 4b. Classification Report
    report = classification_report(y_test, rf_preds, output_dict=True, zero_division=0)
    detailed_metrics = []
    for key, vals in report.items():
        if isinstance(vals, dict) and 'precision' in vals:
            try:
                label_name = le.inverse_transform([int(key)])[0] if key.isdigit() else key
            except:
                label_name = key
            detailed_metrics.append({
                'name': str(label_name)[:20],
                'precision': round(vals['precision'], 3),
                'recall': round(vals['recall'], 3),
                'f1': round(vals['f1-score'], 3),
                'support': int(vals['support'])
            })
    
    # 4c. ROC Curves
    print("[ENGINE] Calculating ROC curves...")
    roc_data = calculate_roc_data(y_test, rf_proba, range(len(classes)))
    
    # 4d. Learning Curve
    learning_data = calculate_learning_curve_data(rf, X_train, y_train)
    
    # 4e. Feature Importance
    print("[ENGINE] Calculating feature importance...")
    feature_names = trained_models.get('feature_names', [])[:len(rf.feature_importances_)]
    importances = rf.feature_importances_
    indices = np.argsort(importances)[::-1][:15]  # Top 15
    feature_importance = [
        {'name': str(feature_names[i]) if i < len(feature_names) else f"F{i}", 
         'importance': round(float(importances[i]), 4)}
        for i in indices
    ]
    
    # 4f. Cross Validation
    print("[ENGINE] Running cross-validation...")
    cv_scores = cross_val_score(rf, X_train[:3000], y_train[:3000], cv=5, n_jobs=-1)
    
    # 4g. ISO Score Distribution
    print("[ENGINE] Processing ISO score distributions...")
    y_test_labels = le.inverse_transform(y_test)
    benign_scores = [float(iso_scores[i]) for i in range(len(iso_scores)) 
                     if 'BENIGN' in str(y_test_labels[i]).upper()]
    attack_scores = [float(iso_scores[i]) for i in range(len(iso_scores)) 
                     if 'BENIGN' not in str(y_test_labels[i]).upper()]
    
    def make_histogram(data, bins=20):
        if not data:
            return []
        hist, edges = np.histogram(data, bins=bins)
        return [{'x': round((edges[i] + edges[i+1])/2, 3), 'y': int(hist[i])} 
                for i in range(len(hist))]
    
    # 4h. PCA Visualization
    print("[ENGINE] Running PCA projection...")
    pca = PCA(n_components=2)
    X_pca = pca.fit_transform(X_test[:1500])
    pca_scatter = [
        {'x': round(float(X_pca[i][0]), 3),
         'y': round(float(X_pca[i][1]), 3),
         'type': 'Attack' if 'BENIGN' not in str(y_test_labels[i]).upper() else 'Benign'}
        for i in range(len(X_pca))
    ]
    
    # ==========================================
    # 5. BUILD METRICS OBJECT
    # ==========================================
    print("\n[ENGINE] Building metrics object...")
    
    metrics = {
        'summary': {
            'total_samples': len(X_train) + len(X_test),
            'train_samples': len(X_train),
            'test_samples': len(X_test),
            'features': X_train.shape[1],
            'classes': len(classes),
            'class_names': [str(c) for c in classes]
        },
        'random_forest': {
            'accuracy': round(rf_accuracy, 4),
            'f1_score': round(rf_f1, 4),
            'precision': round(rf_precision, 4),
            'recall': round(rf_recall, 4),
            'detailed': detailed_metrics
        },
        'xgboost': {
            'accuracy': round(xgb_accuracy, 4),
            'f1_score': round(xgb_f1, 4)
        },
        'isolation_forest': {
            'outlier_count': outlier_count,
            'outlier_ratio': round(outlier_count / len(X_test), 4),
            'mean_benign_score': round(np.mean(benign_scores), 4) if benign_scores else 0,
            'mean_attack_score': round(np.mean(attack_scores), 4) if attack_scores else 0,
            'benign_distribution': make_histogram(benign_scores),
            'attack_distribution': make_histogram(attack_scores),
            'pca_scatter': pca_scatter
        },
        'confusion_matrix': {
            'matrix': cm.tolist(),
            'labels': cm_labels
        },
        'roc_curves': roc_data,
        'learning_curve': learning_data,
        'feature_importance': feature_importance,
        'cross_validation': {
            'scores': [round(s, 4) for s in cv_scores.tolist()],
            'mean': round(cv_scores.mean(), 4),
            'std': round(cv_scores.std(), 4)
        }
    }
    
    # ==========================================
    # 6. CREATE SCALED SAMPLES FOR UI
    # ==========================================
    print("\n[ENGINE] Creating scaled samples for testing...")
    scaled_samples = {}
    y_test_labels = le.inverse_transform(y_test)
    
    # Get one sample per class from the TEST SET (already scaled!)
    for i, label in enumerate(y_test_labels):
        label_str = str(label)
        if label_str not in scaled_samples:
            # X_test is already scaled, so these work directly with the model
            scaled_samples[label_str] = X_test[i].tolist()
    
    trained_models['samples'] = scaled_samples
    print(f"[ENGINE] Created {len(scaled_samples)} scaled samples: {list(scaled_samples.keys())}")
    
    # ==========================================
    # 7. SAVE MODELS
    # ==========================================
    print("\n[ENGINE] Saving models...")
    try:
        if not os.path.exists(MODEL_DIR):
            os.makedirs(MODEL_DIR)
        
        joblib.dump(rf, get_model_path('rf_model'))
        joblib.dump(iso, get_model_path('iso_model'))
        joblib.dump(xgb, get_model_path('xgb_model'))
        joblib.dump(scaler, get_model_path('scaler'))
        joblib.dump(scaled_samples, get_model_path('samples'))  # Save SCALED samples
        joblib.dump(trained_models['feature_names'], get_model_path('feature_names'))
        joblib.dump(le, get_model_path('label_encoder'))
        joblib.dump(metrics, get_model_path('metrics'))
        
        # Save AA-RF if it was trained
        if 'aa_rf' in trained_models['models']:
            joblib.dump(trained_models['models']['aa_rf'], get_model_path('aa_rf_model'))
            print("[ENGINE] AA-RF model saved successfully!")
        
        print("[ENGINE] Models saved successfully!")
    except Exception as e:
        print(f"[ENGINE] ERROR saving: {e}")
    
    trained_models['metrics'] = metrics
    
    print("\n" + "="*60)
    print("[ENGINE] TRAINING COMPLETE")
    print(f"[ENGINE] RF Accuracy: {rf_accuracy*100:.2f}%")
    print(f"[ENGINE] CV Mean: {cv_scores.mean()*100:.2f}%")
    print("="*60 + "\n")
    
    return metrics


def load_persisted_models():
    """Load cached models from disk."""
    try:
        trained_models['models']['rf'] = joblib.load(get_model_path('rf_model'))
        trained_models['models']['iso'] = joblib.load(get_model_path('iso_model'))
        trained_models['scaler'] = joblib.load(get_model_path('scaler'))
        trained_models['label_encoder'] = joblib.load(get_model_path('label_encoder'))
        trained_models['samples'] = joblib.load(get_model_path('samples'))
        trained_models['feature_names'] = joblib.load(get_model_path('feature_names'))
        trained_models['metrics'] = joblib.load(get_model_path('metrics'))
        
        # Load AA-RF if it exists
        try:
            trained_models['models']['aa_rf'] = joblib.load(get_model_path('aa_rf_model'))
            print("[ENGINE] AA-RF model loaded successfully!")
        except:
            print("[ENGINE] AA-RF model not found, will train if needed")
        
        return True
    except:
        return False


def predict_hybrid(features, pre_scaled=False):
    """
    Hyper-Precise Adaptive Confidence Gating (ACG) Prediction.
    
    Novelty Justification:
    Standard hybrid models use static weights (e.g., 0.5*RF + 0.5*ISO).
    This dilutes the accuracy of the supervised model when it is HIGHLY confident.
    
    ACG Logic:
    - If RF Confidence > 0.90:  Trust RF 100% (Alpha=1.0) -> Ignores noise from Anomaly Detector
    - If RF Confidence < 0.50:  Trust ISO 80% (Alpha=0.2) -> RF is confused, so rely on Anomaly Signal
    - Otherwise:                Hybrid Vote (Alpha=0.5)
    
    """
    if 'rf' not in trained_models['models']:
        load_persisted_models()
    
    try:
        rf = trained_models['models'].get('rf')
        iso = trained_models['models'].get('iso')
        scaler = trained_models.get('scaler')
        le = trained_models.get('label_encoder')
        
        if not rf:
            return {'error': 'Models not loaded'}
        
        features_arr = np.array(features).reshape(1, -1)
        features_arr = np.nan_to_num(features_arr)
        
        # Scale if necessary
        max_val = np.max(np.abs(features_arr))
        if scaler and max_val > 100:
            features_arr = scaler.transform(features_arr)
        
        # 1. Supervised Signal (Random Forest)
        rf_pred = rf.predict(features_arr)[0]
        rf_probs = rf.predict_proba(features_arr)[0]
        rf_conf = float(np.max(rf_probs)) # Confidence of the top class
        label = le.inverse_transform([int(rf_pred)])[0] if le else str(rf_pred)
        is_attack_rf = 'BENIGN' not in str(label).upper()
        
        # 2. Unsupervised Signal (Isolation Forest)
        # decision_function: < 0 is anomaly, > 0 is normal
        iso_raw = float(iso.decision_function(features_arr)[0])
        iso_pred = iso.predict(features_arr)[0]
        is_anomaly = iso_pred == -1
        
        # Normalize ISO score to 0-1 range (approximate) for blending
        # -0.5 (very anom) -> 1.0 (High Risk)
        # +0.5 (very normal) -> 0.0 (Low Risk)
        iso_risk_score = 1 - (1 / (1 + np.exp(-3 * iso_raw))) # Sigmoid-ish
        
        # 3. NOVELTY: Adaptive Confidence Gating (ACG)
        
        # Dynamic Alpha Calculation
        if rf_conf > 0.90:
            alpha = 1.0  # High Confidence Mode -> Trust Supervised
            risk_source = "Supervised (Signature)"
        elif rf_conf < 0.60:
            alpha = 0.3  # Low Confidence Mode -> Trust Unsupervised (Anomaly)
            risk_source = "Unsupervised (Anomaly)"
        else:
            alpha = 0.6  # Hybrid Mode
            risk_source = "Hybrid Ensemble"
            
        # Final Weighted Score
        rf_risk_score = rf_conf if is_attack_rf else 0.0
        
        final_risk = (alpha * rf_risk_score) + ((1 - alpha) * iso_risk_score)
        final_risk = min(1.0, max(0.0, final_risk)) * 100 # Scale to 0-100
        
        # Zero-Day Override Logic
        # If RF says Benign (High Conf) BUT ISO indicates EXTREME Anomaly -> Override
        # NOTE: Made more conservative to avoid false positives on normal traffic
        if (not is_attack_rf) and (iso_raw < -0.35) and (rf_conf < 0.85):
            final_risk = max(final_risk, 75.0)  # Lowered from 85 to reduce false positives
            label = "Potential Zero-Day"
            risk_source = "Heuristic Override"
        
        # Determine Risk Level
        risk_level = "Low"
        if final_risk > 80: risk_level = "Critical"
        elif final_risk > 50: risk_level = "High"
        elif final_risk > 20: risk_level = "Medium"
        
        return {
            'prediction': str(label),
            'confidence': round(rf_conf * 100, 2),
            'is_anomaly': bool(is_anomaly),
            'iso_score': round(iso_raw, 4),
            'risk_level': risk_level,
            'risk_score': round(final_risk, 1),
            'method': f"ACG ({risk_source})",
            'alpha': round(alpha, 2)
        }
    except Exception as e:
        return {'error': str(e)}

def get_feature_config():
    """Get feature configuration for UI."""
    if 'rf' not in trained_models['models']:
        load_persisted_models()
    
    cols = trained_models.get('feature_names', [f"F{i}" for i in range(78)])
    rf = trained_models['models'].get('rf')
    
    if rf and hasattr(rf, 'feature_importances_'):
        importances = rf.feature_importances_
        indices = np.argsort(importances)[::-1]
        return [
            {'index': int(indices[i]), 'name': str(cols[indices[i]]) if indices[i] < len(cols) else f"F{indices[i]}", 
             'min': 0, 'max': 100000, 'default': 0}
            for i in range(min(20, len(indices)))
        ]
    return []


def get_base_vector():
    """Get base feature vector."""
    if not trained_models['samples']:
        load_persisted_models()
    
    samples = trained_models.get('samples', {})
    for k in samples:
        if 'BENIGN' in str(k).upper():
            return samples[k]
    if samples:
        return list(samples.values())[0]
    return [0.0] * 78


def generate_test_suite():
    """Generate test cases for validation."""
    if not trained_models['samples']:
        load_persisted_models()
    
    samples = list(trained_models.get('samples', {}).items())
    if not samples:
        return []
    
    suite = []
    for i in range(min(30, len(samples) * 3)):
        label, feats = samples[i % len(samples)]
        is_fresh = i < len(samples)
        suite.append({
            'id': f"{'SIG' if is_fresh else 'VAR'}-{i+1:02d}",
            'type': 'Signature' if is_fresh else 'Variant',
            'label': label,
            'features': feats if is_fresh else [f + random.uniform(-0.1, 0.1) for f in feats],
            'desc': f"{'Known' if is_fresh else 'Generated'}: {label}"
        })
    return suite
