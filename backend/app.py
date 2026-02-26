from flask import Flask, jsonify, request
from flask_cors import CORS
import requests
import time
from model_engine import train_all_models, load_persisted_models, get_feature_config, generate_test_suite, get_base_vector, trained_models
import sys

# Fix Windows console encoding issues when running in subprocess
try:
    if sys.stdout is not None:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if sys.stderr is not None:
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
except (AttributeError, OSError):
    pass  # Python < 3.7 or non-supporting platform

# Import advanced prediction service showcasing all algorithms
from advanced_prediction_service import predict_advanced

app = Flask(__name__)
CORS(app)

@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'healthy'})

@app.route('/train', methods=['POST'])
def train():
    try:
        metrics = train_all_models(force=True)
        return jsonify({'status': 'success', 'metrics': metrics})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/metrics', methods=['GET'])
def metrics():
    print("[METRICS] === REQUEST RECEIVED ===", flush=True)

    try:
        # Step 1: Try loading from persisted pkl (fast, < 1 sec)
        if not trained_models['models'].get('rf') or not trained_models.get('metrics'):
            print("[METRICS] Models not in memory — loading from disk...", flush=True)
            loaded = load_persisted_models()
            if loaded:
                print("[METRICS] Loaded from pkl cache OK", flush=True)
            else:
                # pkl missing — train from scratch (slow, only on first run)
                print("[METRICS] No pkl found — training from scratch...", flush=True)
                train_all_models(force=True)

        metrics_data = trained_models.get('metrics', {})

        if not metrics_data:
            return jsonify({'status': 'error', 'message': 'Metrics not available. Training may have failed. Check backend logs.'}), 503

        print(f"[METRICS] Returning {len(metrics_data)} keys", flush=True)

        # numpy-safe serializer
        import numpy as np
        def numpy_clean(obj):
            if isinstance(obj, dict):
                return {k: numpy_clean(v) for k, v in obj.items()}
            if isinstance(obj, list):
                return [numpy_clean(i) for i in obj]
            if isinstance(obj, (np.integer,)):
                return int(obj)
            if isinstance(obj, (np.floating,)):
                return float(obj)
            if isinstance(obj, np.ndarray):
                return obj.tolist()
            return obj

        return jsonify({'status': 'success', 'metrics': numpy_clean(metrics_data)})

    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        print(f"[METRICS] ERROR: {e}\n{tb}", flush=True)
        return jsonify({'status': 'error', 'message': str(e), 'detail': tb}), 500

@app.route('/predict', methods=['POST'])
def predict():
    """
    Advanced prediction endpoint using ALL algorithms:
    - AA-RF (Adaptive Anomaly-Guided Random Forest)
    - Ensemble Isolation Forest (3 specialized detectors)
    - Zero-Day Detector
    - XAI/SHAP Explainability
    """
    data = request.json.get('features')
    result = predict_advanced(data)  # Use advanced service
    if 'error' in result:
        return jsonify({'status': 'error', 'message': result['error']})
    return jsonify({'status': 'success', 'prediction': result})

@app.route('/simulate', methods=['POST'])
def simulate():
    """V5 Attack Simulator Endpoint."""
    data = request.json.get('features')
    
    # 1. Run Advanced IDS (all algorithms)
    result = predict_advanced(data)
    if 'error' in result: return jsonify({'status': 'error', 'message': result['error']})
    
    # 2. Simulate Firewall Logic
    # If Risk > Medium -> BLOCK
    # If Risk Low -> ALLOW
    
    action = "ALLOW"
    http_code = 200
    msg = "Traffic Authorized"
    
    if result['risk_level'] in ['High', 'Critical']:
        action = "BLOCK"
        http_code = 403
        msg = "Firewall Intevention: Malicious Signature"
    elif result['risk_level'] == 'Medium':
        action = "FLAG"
        http_code = 202
        msg = "Traffic Flagged for Review"
        
    return jsonify({
        'status': 'success',
        'simulation': {
            'action': action,
            'http_code': http_code,
            'message': msg,
            'detection': result
        }
    })

@app.route('/config/features', methods=['GET'])
def config_features():
    conf = get_feature_config()
    return jsonify({'status': 'success', 'config': conf})

@app.route('/config/base-vector', methods=['GET'])
def base_vector():
    vec = get_base_vector()
    return jsonify({'status': 'success', 'vector': vec})

@app.route('/test-suite', methods=['GET'])
def test_suite():
    suite = generate_test_suite()
    return jsonify({'status': 'success', 'suite': suite})

@app.route('/batch-predict', methods=['POST'])
def batch_predict():
    """Batch prediction using advanced algorithms for validation suite."""
    items = request.json.get('batch')
    results = []
    for item in items:
        meta = item if isinstance(item, dict) else {}
        feats = item.get('features') if isinstance(item, dict) else item
        pred = predict_advanced(feats)  # Use advanced prediction
        res_entry = {**meta, 'prediction': pred}
        if 'features' in res_entry:
            del res_entry['features']
        results.append(res_entry)
    return jsonify({'status': 'success', 'results': results})

@app.route('/samples', methods=['GET'])
def samples():
    data = trained_models.get('samples', {})
    return jsonify({'status': 'success', 'samples': data})

@app.route('/check-website', methods=['POST'])
def check_website():
    target = request.json.get('url')
    if not target.startswith('http'): target = 'http://' + target
    try:
        s = time.time()
        r = requests.get(target, timeout=3)
        return jsonify({'status': 'success', 'code': r.status_code, 'latency': round((time.time()-s)*1000,2), 'available': r.status_code<400})
    except Exception as e:
        return jsonify({'status': 'success', 'available': False, 'error': str(e)})

@app.route('/sample-features/<string:attack_type>', methods=['GET'])
def get_sample_features(attack_type):
    """Get sample feature vector for specific attack type for Manual Test tab."""
    samples = trained_models.get('samples', {})
    
    # Map frontend attack types to backend sample keys
    type_mapping = {
        'ddos': 'DDoS',
        'portscan': 'PortScan', 
        'sqli': 'Web Attack',
        'benign': 'BENIGN'
    }
    
    search_key = type_mapping.get(attack_type.lower(), attack_type)
    
    # Find matching sample in stored samples
    for key, features in samples.items():
        if search_key.upper() in key.upper():
            # Convert to list if numpy array
            feature_list = features if isinstance(features, list) else (features.tolist() if hasattr(features, 'tolist') else list(features))
            return jsonify({
                'status': 'success',
                'features': feature_list,
                'attack_type': key
            })
    
    # Fallback to zeros if sample not found
    return jsonify({
        'status': 'success',
        'features': [0.0] * 78,
        'attack_type': 'Unknown'
    })

if __name__ == '__main__':
    # Disable reloader to prevent pygments SystemError crash on Windows
    # See: https://github.com/pallets/flask/issues/4803
    app.run(debug=False, port=5000, use_reloader=False)

