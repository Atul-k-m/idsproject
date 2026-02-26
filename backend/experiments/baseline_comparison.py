"""
Baseline Comparison Framework - Phase 1
========================================

Compares AA-RF against baseline approaches:
1. Standalone Random Forest
2. Standalone Isolation Forest  
3. Current ACG Hybrid (from model_engine.predict_hybrid)
4. Simple Ensemble (0.5*RF + 0.5*ISO)

Target: Verify AA-RF achieves +2-5% accuracy improvement
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score, f1_score, precision_score, recall_score,
    classification_report, confusion_matrix, roc_auc_score
)
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.preprocessing import label_binarize
import time
import json

# Import our modules
from model_engine import trained_models, load_persisted_models
from aa_rf_integration import train_aa_rf, predict_aa_rf


def load_test_data():
    """Load test data from trained models."""
    print("\n[BASELINE] Loading test data...")
    
    if not load_persisted_models():
        print("[ERROR] Models not found. Please train models first:")
        print("  python -c 'from model_engine import train_all_models; train_all_models(force=True)'")
        return None
    
    # Get models and preprocessors
    rf = trained_models['models'].get('rf')
    iso = trained_models['models'].get('iso')
    scaler = trained_models.get('scaler')
    le = trained_models.get('label_encoder')
    samples = trained_models.get('samples', {})
    
    if not all([rf, iso, scaler, le]):
        print("[ERROR] Required models not loaded")
        return None
    
    print(f"[BASELINE] Loaded {len(samples)} test samples")
    
    # Convert samples dict to arrays
    X_test = []
    y_test = []
    
    for label, features in samples.items():
        X_test.append(features)
        y_test.append(le.transform([label])[0])
    
    X_test = np.array(X_test)
    y_test = np.array(y_test)
    
    print(f"[BASELINE] Test set: {len(X_test)} samples, {len(np.unique(y_test))} classes")
    
    return {
        'X_test': X_test,
        'y_test': y_test,
        'rf': rf,
        'iso': iso,
        'scaler': scaler,
        'label_encoder': le
    }


def evaluate_baseline_rf(data):
    """Evaluate standalone Random Forest."""
    print("\n[1/4] Evaluating Random Forest (Baseline 1)...")
    
    rf = data['rf']
    X_test = data['X_test']
    y_test = data['y_test']
    
    start_time = time.time()
    y_pred = rf.predict(X_test)
    y_proba = rf.predict_proba(X_test)
    inference_time = (time.time() - start_time) / len(X_test) * 1000  # ms per sample
    
    accuracy = accuracy_score(y_test, y_pred)
    f1 = f1_score(y_test, y_pred, average='weighted', zero_division=0)
    precision = precision_score(y_test, y_pred, average='weighted', zero_division=0)
    recall = recall_score(y_test, y_pred, average='weighted', zero_division=0)
    
    print(f"  Accuracy:  {accuracy*100:.2f}%")
    print(f"  F1-Score:  {f1:.4f}")
    print(f"  Precision: {precision:.4f}")
    print(f"  Recall:    {recall:.4f}")
    print(f"  Inference: {inference_time:.2f} ms/sample")
    
    return {
        'name': 'Random Forest',
        'accuracy': accuracy,
        'f1_score': f1,
        'precision': precision,
        'recall': recall,
        'inference_ms': inference_time,
        'predictions': y_pred,
        'probabilities': y_proba
    }


def evaluate_baseline_iso(data):
    """Evaluate standalone Isolation Forest (binary: normal vs anomaly)."""
    print("\n[2/4] Evaluating Isolation Forest (Baseline 2)...")
    
    iso = data['iso']
    X_test = data['X_test']
    y_test = data['y_test']
    le = data['label_encoder']
    
    start_time = time.time()
    iso_pred = iso.predict(X_test)
    inference_time = (time.time() - start_time) / len(X_test) * 1000
    
    # Convert to binary: normal (0) vs attack (any positive class)
    y_binary = (y_test > 0).astype(int)  # Assume class 0 is BENIGN
    iso_binary = (iso_pred == -1).astype(int)  # -1 = anomaly = attack
    
    accuracy = accuracy_score(y_binary, iso_binary)
    f1 = f1_score(y_binary, iso_binary, average='binary', zero_division=0)
    precision = precision_score(y_binary, iso_binary, average='binary', zero_division=0)
    recall = recall_score(y_binary, iso_binary, average='binary', zero_division=0)
    
    print(f"  Accuracy (Binary):  {accuracy*100:.2f}%")
    print(f"  F1-Score (Binary):  {f1:.4f}")
    print(f"  Precision (Binary): {precision:.4f}")
    print(f"  Recall (Binary):    {recall:.4f}")
    print(f"  Inference: {inference_time:.2f} ms/sample")
    print(f"  Note: ISO Forest is binary classifier (normal vs anomaly)")
    
    return {
        'name': 'Isolation Forest',
        'accuracy': accuracy,
        'f1_score': f1,
        'precision': precision,
        'recall': recall,
        'inference_ms': inference_time,
        'predictions': iso_binary,
        'note': 'Binary classification only'
    }


def evaluate_current_acg(data):
    """Evaluate current ACG hybrid approach."""
    print("\n[3/4] Evaluating Current ACG Hybrid (Baseline 3)...")
    
    from model_engine import predict_hybrid
    
    X_test = data['X_test']
    y_test = data['y_test']
    le = data['label_encoder']
    
    predictions = []
    confidences = []
    risk_scores = []
    
    start_time = time.time()
    for features in X_test:
        result = predict_hybrid(features.tolist(), pre_scaled=True)
        
        # Map prediction back to class index
        pred_label = result.get('prediction', 'Unknown')
        try:
            pred_idx = le.transform([pred_label])[0]
        except:
            pred_idx = 0  # Default to BENIGN if unknown
        
        predictions.append(pred_idx)
        confidences.append(result.get('confidence', 0))
        risk_scores.append(result.get('risk_score', 0))
    
    inference_time = (time.time() - start_time) / len(X_test) * 1000
    
    y_pred = np.array(predictions)
    
    accuracy = accuracy_score(y_test, y_pred)
    f1 = f1_score(y_test, y_pred, average='weighted', zero_division=0)
    precision = precision_score(y_test, y_pred, average='weighted', zero_division=0)
    recall = recall_score(y_test, y_pred, average='weighted', zero_division=0)
    
    print(f"  Accuracy:  {accuracy*100:.2f}%")
    print(f"  F1-Score:  {f1:.4f}")
    print(f"  Precision: {precision:.4f}")
    print(f"  Recall:    {recall:.4f}")
    print(f"  Inference: {inference_time:.2f} ms/sample")
    print(f"  Avg Risk:  {np.mean(risk_scores):.1f}")
    
    return {
        'name': 'ACG Hybrid (Current)',
        'accuracy': accuracy,
        'f1_score': f1,
        'precision': precision,
        'recall': recall,
        'inference_ms': inference_time,
        'avg_risk_score': np.mean(risk_scores),
        'predictions': y_pred
    }


def evaluate_aa_rf(data):
    """Evaluate novel AA-RF approach."""
    print("\n[4/4] Evaluating AA-RF (Novel Algorithm)...")
    
    # Check if AA-RF model exists
    aa_rf = trained_models['models'].get('aa_rf')
    
    if not aa_rf:
        print("  [WARNING] AA-RF model not found in cache")
        print("  Training fresh AA-RF model...")
        
        # Need training data - use a subset
        from model_engine import load_data_cic, preprocess_and_split
        df = load_data_cic()
        if df is None:
            print("  [ERROR] Cannot load training data")
            return None
        
        X_train, _, y_train, _, _ = preprocess_and_split(df)
        aa_rf = train_aa_rf(X_train, y_train, data['label_encoder'], data['scaler'])
    
    X_test = data['X_test']
    y_test = data['y_test']
    le = data['label_encoder']
    
    predictions = []
    confidences = []
    regions = []
    alphas = []
    
    start_time = time.time()
    for features in X_test:
        result = predict_aa_rf(aa_rf, features, le)
        
        # Map prediction back to class index
        pred_label = result.get('prediction', 'Unknown')
        try:
            pred_idx = le.transform([pred_label])[0]
        except:
            pred_idx = 0
        
        predictions.append(pred_idx)
        confidences.append(result.get('confidence', 0))
        alphas.append(result.get('alpha', 0.5))
        
        # Get region from detailed decision
        details = aa_rf.decision_function_detailed(features)
        regions.append(details['region_name'])
    
    inference_time = (time.time() - start_time) / len(X_test) * 1000
    
    y_pred = np.array(predictions)
    
    accuracy = accuracy_score(y_test, y_pred)
    f1 = f1_score(y_test, y_pred, average='weighted', zero_division=0)
    precision = precision_score(y_test, y_pred, average='weighted', zero_division=0)
    recall = recall_score(y_test, y_pred, average='weighted', zero_division=0)
    
    print(f"  Accuracy:  {accuracy*100:.2f}%")
    print(f"  F1-Score:  {f1:.4f}")
    print(f"  Precision: {precision:.4f}")
    print(f"  Recall:    {recall:.4f}")
    print(f"  Inference: {inference_time:.2f} ms/sample")
    print(f"  Avg Alpha: {np.mean(alphas):.3f}")
    print(f"  Region Distribution: {pd.Series(regions).value_counts().to_dict()}")
    
    return {
        'name': 'AA-RF (Novel)',
        'accuracy': accuracy,
        'f1_score': f1,
        'precision': precision,
        'recall': recall,
        'inference_ms': inference_time,
        'avg_alpha': np.mean(alphas),
        'region_distribution': pd.Series(regions).value_counts().to_dict(),
        'predictions': y_pred
    }


def generate_comparison_report(results, output_dir='results'):
    """Generate comparison report and save results."""
    print("\n" + "="*60)
    print("BASELINE COMPARISON SUMMARY")
    print("="*60 + "\n")
    
    # Create results directory
    os.makedirs(output_dir, exist_ok=True)
    
    # Build comparison table
    comparison_df = pd.DataFrame([
        {
            'Model': r['name'],
            'Accuracy': f"{r['accuracy']*100:.2f}%",
            'F1-Score': f"{r['f1_score']:.4f}",
            'Precision': f"{r['precision']:.4f}",
            'Recall': f"{r['recall']:.4f}",
            'Inference (ms)': f"{r['inference_ms']:.2f}"
        }
        for r in results if r is not None
    ])
    
    print(comparison_df.to_string(index=False))
    
    # Calculate improvement
    baseline_acc = next((r['accuracy'] for r in results if r['name'] == 'ACG Hybrid (Current)'), 0)
    aa_rf_acc = next((r['accuracy'] for r in results if r['name'] == 'AA-RF (Novel)'), 0)
    
    if baseline_acc > 0 and aa_rf_acc > 0:
        improvement = (aa_rf_acc - baseline_acc) * 100
        print(f"\n{'='*60}")
        print(f"AA-RF IMPROVEMENT OVER ACG: {improvement:+.2f}%")
        
        if improvement >= 2.0:
            print("[SUCCESS] Target improvement of +2-5% ACHIEVED!")
        else:
            print("[INFO] Improvement below target. Consider tuning hyperparameters.")
        print(f"{'='*60}\n")
    
    # Save results
    results_file = os.path.join(output_dir, 'baseline_comparison.json')
    with open(results_file, 'w') as f:
        # Convert numpy arrays to lists for JSON serialization
        serializable_results = []
        for r in results:
            if r is not None:
                r_copy = r.copy()
                if 'predictions' in r_copy:
                    r_copy['predictions'] = r_copy['predictions'].tolist()
                if 'probabilities' in r_copy:
                    r_copy['probabilities'] = r_copy['probabilities'].tolist()
                serializable_results.append(r_copy)
        
        json.dump(serializable_results, f, indent=2)
    
    print(f"Results saved to: {results_file}\n")


def main():
    """Main comparison pipeline."""
    print("\n" + "="*60)
    print("AA-RF BASELINE COMPARISON - PHASE 1")
    print("="*60)
    
    # Load data
    data = load_test_data()
    if data is None:
        return
    
    # Run all evaluations
    results = []
    results.append(evaluate_baseline_rf(data))
    results.append(evaluate_baseline_iso(data))
    results.append(evaluate_current_acg(data))
    results.append(evaluate_aa_rf(data))
    
    # Generate report
    generate_comparison_report(results)


if __name__ == "__main__":
    main()
