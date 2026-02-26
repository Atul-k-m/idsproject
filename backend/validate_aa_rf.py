"""
Quick Validation Script for AA-RF
==================================

Run basic tests without pytest dependency.
"""

import numpy as np
from sklearn.datasets import make_classification
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, f1_score

print("="*60)
print("AA-RF VALIDATION SCRIPT")
print("="*60)

# Import AA-RF modules
try:
    from aa_rf_model import AdaptiveAnomalyGuidedRF
    from aa_rf_integration import train_aa_rf, predict_aa_rf
    print("[OK] AA-RF modules imported successfully")
except Exception as e:
    print(f"[FAIL] Import failed: {e}")
    exit(1)

# Create synthetic data
print("\n[1/5] Creating synthetic dataset...")
X, y = make_classification(
    n_samples=500,
    n_features=78,
    n_informative=50,
    n_classes=3,
    random_state=42
)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.3, random_state=42
)

scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

le = LabelEncoder()
y_train_encoded = le.fit_transform(y_train)
y_test_encoded = le.transform(y_test)

print(f"[OK] Dataset: {len(X_train_scaled)} train, {len(X_test_scaled)} test, {len(le.classes_)} classes")

# Test 1: Model Training
print("\n[2/5] Testing AA-RF training...")
try:
    model = train_aa_rf(X_train_scaled, y_train_encoded, le, scaler)
    print("[OK] AA-RF trained successfully")
except Exception as e:
    print(f"[FAIL] Training failed: {e}")
    import traceback
    traceback.print_exc()
    exit(1)

# Test 2: Single Prediction
print("\n[3/5] Testing single prediction...")
try:
    sample = X_test_scaled[0]
    result = predict_aa_rf(model, sample, le)
    
    print(f"[OK] Prediction: {result['prediction']}")
    print(f"  - Confidence: {result['confidence']}%")
    print(f"  - Risk Level: {result['risk_level']}")
    print(f"  - Method: {result['method']}")
    print(f"  - Alpha: {result['alpha']}")
    
    # Verify output format
    required_keys = ['prediction', 'confidence', 'risk_level', 'risk_score', 'method', 'alpha']
    for key in required_keys:
        assert key in result, f"Missing key: {key}"
    
    print("[OK] Output format valid")
except Exception as e:
    print(f"[FAIL] Prediction failed: {e}")
    import traceback
    traceback.print_exc()
    exit(1)

# Test 3: Batch Prediction Accuracy
print("\n[4/5] Testing batch predictions...")
try:
    predictions = []
    for i in range(len(X_test_scaled)):
        result = predict_aa_rf(model, X_test_scaled[i], le)
        pred_label = result['prediction']
        pred_encoded = le.transform([pred_label])[0]
        predictions.append(pred_encoded)
    
    predictions = np.array(predictions)
    accuracy = accuracy_score(y_test_encoded, predictions)
    f1 = f1_score(y_test_encoded, predictions, average='weighted')
    
    print(f"[OK] Batch prediction complete")
    print(f"  - Accuracy: {accuracy:.4f}")
    print(f"  - F1-Score: {f1:.4f}")
    
    if accuracy < 0.5:
        print("[WARN] Accuracy below 50% on synthetic data")
except Exception as e:
    print(f"[FAIL] Batch prediction failed: {e}")
    import traceback
    traceback.print_exc()
    exit(1)

# Test 4: Feature Space Partitioning
print("\n[5/5] Testing feature space partitioning...")
try:
    iso_scores = model.iso_forest.decision_function(X_test_scaled)
    regions = model.partitioner.partition(iso_scores)
    
    n_normal = np.sum(regions == 2)
    n_borderline = np.sum(regions == 1)
    n_anomalous = np.sum(regions == 0)
    
    print(f"[OK] Partitioning successful:")
    print(f"  - Normal: {n_normal} ({n_normal/len(regions)*100:.1f}%)")
    print(f"  - Borderline: {n_borderline} ({n_borderline/len(regions)*100:.1f}%)")
    print(f"  - Anomalous: {n_anomalous} ({n_anomalous/len(regions)*100:.1f}%)")
    
    assert n_normal + n_borderline + n_anomalous == len(regions)
    print("[OK] Region counts sum correctly")
except Exception as e:
    print(f"[FAIL] Partitioning test failed: {e}")
    import traceback
    traceback.print_exc()
    exit(1)

print("\n" + "="*60)
print("[OK] ALL TESTS PASSED!")
print("="*60)
print("\nAA-RF Phase 1 implementation validated successfully.")
print("Ready to proceed to comparison with baseline models.")
