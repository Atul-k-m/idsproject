"""
AA-RF Integration Module
========================

Provides wrapper functions to integrate the novel AA-RF algorithm
with the existing Sentinel IDS architecture.
"""

from aa_rf_model import AdaptiveAnomalyGuidedRF
import numpy as np


def train_aa_rf(X_train, y_train, label_encoder, scaler):
    """
    Train AA-RF model as alternative to current hybrid approach.
    
    Args:
        X_train: Training features (scaled)
        y_train: Training labels (encoded)
        label_encoder: LabelEncoder instance
        scaler: StandardScaler instance
    
    Returns:
        Trained AA-RF model
    """
    print("\n" + "="*60)
    print("[AA-RF INTEGRATION] Training Novel AA-RF Model")
    print("="*60 + "\n")
    
    model = AdaptiveAnomalyGuidedRF(
        n_estimators=100,
        max_depth=15,
        contamination=0.1
    )
    
    model.fit(X_train, y_train, label_encoder, scaler)
    
    return model


def predict_aa_rf(model, features, label_encoder):
    """
    Wrapper for AA-RF prediction compatible with existing API.
    
    Args:
        model: Trained AA-RF model
        features: Feature vector (78 values)
        label_encoder: LabelEncoder for class names
    
    Returns:
        dict with prediction details (compatible with current format)
    """
    features_arr = np.array(features).reshape(1, -1)
    features_arr = np.nan_to_num(features_arr)
    
    # Get detailed decision information
    details = model.decision_function_detailed(features_arr[0])
    
    # Get final prediction
    pred_idx = np.argmax(details['final_probs'])
    pred_label = label_encoder.inverse_transform([pred_idx])[0]
    
    # Compute risk score
    is_attack = 'BENIGN' not in str(pred_label).upper()
    confidence = details['final_probs'][pred_idx] * 100
    
    # Map ISO score to risk
    iso_score = details['iso_score']
    iso_risk = (1 / (1 + np.exp(3 * iso_score))) * 100
    
    # Weighted risk score
    alpha = details['alpha']
    rf_risk = confidence if is_attack else 0
    final_risk = alpha * rf_risk + (1 - alpha) * iso_risk
    
    # Risk level classification
    if final_risk > 80:
        risk_level = "Critical"
    elif final_risk > 50:
        risk_level = "High"
    elif final_risk > 20:
        risk_level = "Medium"
    else:
        risk_level = "Low"
    
    return {
        'prediction': str(pred_label),
        'confidence': round(confidence, 2),
        'risk_level': risk_level,
        'risk_score': round(final_risk, 1),
        'is_anomaly': details['iso_score'] < -0.1,
        'iso_score': round(details['iso_score'], 4),
        'method': f"AA-RF ({details['region_name']} Region)",
        'alpha': round(alpha, 2),
        'model_used': details['model_used']
    }


def compare_baselines(X_test, y_test, models_dict, label_encoder):
    """
    Compare AA-RF against baseline approaches.
    
    Args:
        X_test: Test features
        y_test: Test labels
        models_dict: dict with 'aa_rf', 'rf', 'iso', 'current_hybrid'
        label_encoder: LabelEncoder
    
    Returns:
        Comparison metrics dict
    """
    from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
    
    print("\n" + "="*60)
    print("[BASELINE COMPARISON] Evaluating Models")
    print("="*60 + "\n")
    
    results = {}
    
    for model_name, model in models_dict.items():
        print(f"[EVAL] Testing {model_name}...")
        
        if model_name == 'aa_rf':
            # Use AA-RF predict
            preds = []
            for X in X_test:
                result = predict_aa_rf(model, X, label_encoder)
                # Convert prediction back to encoded label
                pred_encoded = label_encoder.transform([result['prediction']])[0]
                preds.append(pred_encoded)
            preds = np.array(preds)
        
        elif model_name == 'rf':
            # Standard RF
            preds = model.predict(X_test)
        
        elif model_name == 'iso':
            # Isolation Forest (binary: normal vs anomaly)
            iso_preds = model.predict(X_test)
            # Map: 1 (inlier) -> 0 (BENIGN), -1 (outlier) -> random attack class
            preds = np.where(iso_preds == 1, 0, np.random.randint(1, len(label_encoder.classes_), len(iso_preds)))
        
        else:  # current_hybrid
            # Use existing predict_hybrid logic
            preds = []
            for X in X_test:
                # This would call the existing model_engine.predict_hybrid
                # For now, skip or implement wrapper
                pass
            continue
        
        # Compute metrics
        accuracy = accuracy_score(y_test, preds)
        f1 = f1_score(y_test, preds, average='weighted')
        precision = precision_score(y_test, preds, average='weighted', zero_division=0)
        recall = recall_score(y_test, preds, average='weighted', zero_division=0)
        
        results[model_name] = {
            'accuracy': round(accuracy, 4),
            'f1_score': round(f1, 4),
            'precision': round(precision, 4),
            'recall': round(recall, 4)
        }
        
        print(f"[{model_name}] Accuracy: {accuracy:.4f}, F1: {f1:.4f}")
    
    return results
