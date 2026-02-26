"""
AA-RF Model Persistence Verification Script
===========================================

This script verifies that:
1. AA-RF model can be trained
2. AA-RF model can be saved to disk
3. AA-RF model can be loaded from disk
4. Loaded model produces identical predictions
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

import numpy as np
from sklearn.datasets import make_classification
from sklearn.preprocessing import LabelEncoder, StandardScaler
import joblib

print("\n" + "="*60)
print("AA-RF MODEL PERSISTENCE VERIFICATION")
print("="*60 + "\n")

# Import AA-RF
from backend.aa_rf_model import AdaptiveAnomalyGuidedRF

# Create synthetic test data
print("[1/6] Creating synthetic test data...")
X, y = make_classification(
    n_samples=500,
    n_features=78,
    n_informative=40,
    n_classes=5,
    random_state=42
)

scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

le = LabelEncoder()
y_encoded = le.fit_transform(y)

print(f"  [OK] Data created: {len(X)} samples, {X.shape[1]} features, {len(le.classes_)} classes")

# Train AA-RF model
print("\n[2/6] Training AA-RF model...")
model = AdaptiveAnomalyGuidedRF(n_estimators=50, max_depth=10)
model.fit(X_scaled[:400], y_encoded[:400], le, scaler)
print("  [OK] Model trained successfully")

# Make test prediction
print("\n[3/6] Making test prediction...")
test_sample = X_scaled[450]
original_pred = model.predict(np.array([test_sample]))[0]
original_proba = model.predict_proba(test_sample)[0]
original_details = model.decision_function_detailed(test_sample)

print(f"  [OK] Prediction: Class {original_pred}")
print(f"  [OK] Confidence: {np.max(original_proba)*100:.2f}%")
print(f"  [OK] Region: {original_details['region_name']}")
print(f"  [OK] Alpha: {original_details['alpha']:.3f}")

# Save model
print("\n[4/6] Saving model to disk...")
model_path = os.path.join('backend', 'models', 'test_aa_rf_verify.pkl')
model.save(model_path)
file_size = os.path.getsize(model_path)
print(f"  [OK] Model saved to: {model_path}")
print(f"  [OK] File size: {file_size:,} bytes ({file_size/1024:.2f} KB)")

# Load model
print("\n[5/6] Loading model from disk...")
loaded_model = AdaptiveAnomalyGuidedRF.load(model_path)
print("  [OK] Model loaded successfully")

# Verify predictions match
print("\n[6/6] Verifying loaded model predictions...")
loaded_pred = loaded_model.predict(np.array([test_sample]))[0]
loaded_proba = loaded_model.predict_proba(test_sample)[0]
loaded_details = loaded_model.decision_function_detailed(test_sample)

# Compare predictions
pred_match = original_pred == loaded_pred
proba_match = np.allclose(original_proba, loaded_proba, atol=1e-5)
details_match = (
    np.isclose(original_details['iso_score'], loaded_details['iso_score'], atol=1e-5) and
    original_details['region'] == loaded_details['region'] and
    np.isclose(original_details['alpha'], loaded_details['alpha'], atol=1e-5)
)

print(f"  Prediction match: {'[PASS]' if pred_match else '[FAIL]'}")
print(f"  Probability match: {'[PASS]' if proba_match else '[FAIL]'}")
print(f"  Details match: {'[PASS]' if details_match else '[FAIL]'}")

# Cleanup
os.remove(model_path)
print(f"\n  Cleaned up test file: {model_path}")

# Final verdict
print("\n" + "="*60)
if pred_match and proba_match and details_match:
    print("[SUCCESS] ALL TESTS PASSED - AA-RF PERSISTENCE VERIFIED!")
else:
    print("[ERROR] SOME TESTS FAILED - CHECK OUTPUT ABOVE")
print("="*60 + "\n")

