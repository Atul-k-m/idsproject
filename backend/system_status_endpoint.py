"""
System Status API Endpoint
==========================

Provides frontend with AA-RF and feature extraction status.
"""

from flask import jsonify
import os

@app.route('/api/system_status')
def system_status():
    """Get current system status including AA-RF and feature extractor."""
    from feature_extractor import get_feature_extractor
    
    # Check model status
    models_loaded = {
        'rf': 'rf' in model_engine.trained_models['models'],
        'iso': 'iso' in model_engine.trained_models['models'],
        'aa_rf': 'aa_rf' in model_engine.trained_models['models'],
        'xgb': 'xgb' in model_engine.trained_models['models']
    }
    
    # Check if models are persisted
    model_files = {
        'rf_model.pkl': os.path.exists(os.path.join(model_engine.MODEL_DIR, 'rf_model.pkl')),
        'iso_model.pkl': os.path.exists(os.path.join(model_engine.MODEL_DIR, 'iso_model.pkl')),
        'aa_rf_model.pkl': os.path.exists(os.path.join(model_engine.MODEL_DIR, 'aa_rf_model.pkl')),
        'xgb_model.pkl': os.path.exists(os.path.join(model_engine.MODEL_DIR, 'xgb_model.pkl'))
    }
    
    # Feature extractor status
    try:
        extractor = get_feature_extractor()
        feature_status = {
            'initialized': True,
            'capture_running': extractor.is_running,
            'active_flows': extractor.get_flow_count(),
            'mode': 'Real-Time' if extractor.is_running else 'Fallback (Samples)'
        }
    except Exception as e:
        feature_status = {
            'initialized': False,
            'error': str(e),
            'mode': 'Fallback (Samples)'
        }
    
    # Model metrics
    metrics = model_engine.trained_models.get('metrics', {})
    rf_metrics = metrics.get('random_forest', {})
    
    return jsonify({
        'models': {
            'loaded': models_loaded,
            'persisted': model_files,
            'aa_rf_enabled': models_loaded.get('aa_rf', False)
        },
        'feature_extraction': feature_status,
        'performance': {
            'accuracy': rf_metrics.get('accuracy', 0),
            'f1_score': rf_metrics.get('f1_score', 0),
            'precision': rf_metrics.get('precision', 0),
            'recall': rf_metrics.get('recall', 0)
        },
        'sample_count': len(model_engine.trained_models.get('samples', {})),
        'feature_count': len(model_engine.trained_models.get('feature_names', []))
    })
