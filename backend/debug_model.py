import sys
sys.path.insert(0, 'd:/idsm/backend')
from model_engine import predict_hybrid, trained_models, load_persisted_models

# Load models
loaded = load_persisted_models()
print(f'Models loaded: {loaded}')
print(f'RF model exists: {trained_models["models"].get("rf") is not None}')

le = trained_models.get('label_encoder')
if le:
    print(f'Label classes: {list(le.classes_)}')

# Get samples
samples = trained_models.get('samples', {})
print(f'Sample keys: {list(samples.keys())}')

# Test predictions
for key in ['BENIGN', 'Bot', 'DDoS', 'PortScan']:
    sample = samples.get(key)
    if sample:
        result = predict_hybrid(sample)
        print(f'{key}: prediction={result.get("rf_prediction")}, risk={result.get("risk_level")}, score={result.get("risk_score")}')
