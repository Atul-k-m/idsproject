"""
Advanced Prediction Service - Sentinel IDS
============================================

This module integrates ALL research contributions:
1. AA-RF (Adaptive Anomaly-Guided Random Forest) - Phase 1-2
2. Ensemble Isolation Forest - Phase 3
3. Zero-Day Detector - Phase 4
4. XAI/SHAP Explainability - Phase 5

Returns comprehensive predictions with explanations.
"""

import numpy as np
import joblib
import os
from typing import Dict, List, Any

# Import our advanced modules
try:
    from aa_rf_model import AdaptiveAnomalyGuidedRF
    AA_RF_AVAILABLE = True
except:
    AA_RF_AVAILABLE = False
    
try:
    from ensemble_isolation_forest import EnsembleIsolationForest
    ENSEMBLE_IF_AVAILABLE = True
except:
    ENSEMBLE_IF_AVAILABLE = False
    
try:
    from zero_day_detector import ZeroDayDetector
    ZERO_DAY_AVAILABLE = True
except:
    ZERO_DAY_AVAILABLE = False
    
try:
    from xai_explainer import XAIExplainer
    XAI_AVAILABLE = True
except:
    XAI_AVAILABLE = False

MODEL_DIR = os.path.join(os.path.dirname(__file__), 'models')

class AdvancedPredictionService:
    """
    Comprehensive prediction service using all research algorithms.
    """
    
    def __init__(self):
        self.models = {}
        self.scaler = None
        self.label_encoder = None
        self.loaded = False
        
    def load_models(self):
        """Load all available models."""
        if self.loaded:
            return True
            
        try:
            # Load basic models
            model_path = lambda name: os.path.join(MODEL_DIR, f"{name}.pkl")
            
            # Random Forest (baseline)
            if os.path.exists(model_path('rf_model')):
                self.models['rf'] = joblib.load(model_path('rf_model'))
                print("[ADVANCED] Random Forest loaded")
                
            # Isolation Forest (baseline)
            if os.path.exists(model_path('iso_model')):
                self.models['iso'] = joblib.load(model_path('iso_model'))
                print("[ADVANCED] Isolation Forest loaded")
                
            # AA-RF (Novel Hybrid)
            if AA_RF_AVAILABLE and os.path.exists(model_path('aa_rf_model')):
                self.models['aa_rf'] = joblib.load(model_path('aa_rf_model'))
                print("[ADVANCED] AA-RF loaded [OK]")
            else:
                print("[ADVANCED] AA-RF not available (using RF+ISO fallback)")
                
            # Ensemble IF
            if ENSEMBLE_IF_AVAILABLE and os.path.exists(model_path('ensemble_if_model')):
                self.models['ensemble_if'] = joblib.load(model_path('ensemble_if_model'))
                print("[ADVANCED] Ensemble IF loaded [OK]")
            else:
                print("[ADVANCED] Ensemble IF not available")
                
            # Zero-Day Detector
            if ZERO_DAY_AVAILABLE and os.path.exists(model_path('zero_day_model')):
                self.models['zero_day'] = joblib.load(model_path('zero_day_model'))
                print("[ADVANCED] Zero-Day Detector loaded [OK]")
            else:
                print("[ADVANCED] Zero-Day Detector not available")
                
            # XAI Explainer
            if XAI_AVAILABLE:
                self.models['xai'] = XAIExplainer()
                print("[ADVANCED] XAI/SHAP ready [OK]")
                
            # Load preprocessing (CRITICAL - must have these!)
            if os.path.exists(model_path('scaler')):
                self.scaler = joblib.load(model_path('scaler'))
            if os.path.exists(model_path('label_encoder')):
                self.label_encoder = joblib.load(model_path('label_encoder'))
                print("[ADVANCED] Label encoder loaded [OK]")
            else:
                print("[ADVANCED] WARNING: Label encoder not found!")
                self.label_encoder = None
            
            self.loaded = True
            print("[ADVANCED] All available models loaded successfully")
            return True
            
        except Exception as e:
            print(f"[ADVANCED] Error loading models: {e}")
            return False
    
    def predict(self, features: List[float]) -> Dict[str, Any]:
        """
        Comprehensive prediction using all available algorithms.
        
        Args:
            features: 78-dimensional feature vector
            
        Returns:
            Dictionary with predictions from all models and explanations
        """
        if not self.loaded:
            self.load_models()
            
        try:
            # Prepare features
            features_arr = np.array(features).reshape(1, -1)
            features_arr = np.nan_to_num(features_arr)
            
            # Scale if needed
            max_val = np.max(np.abs(features_arr))
            if self.scaler and max_val > 100:
                features_arr = self.scaler.transform(features_arr)
            
            # ===========================================
            # PHASE 1-2: AA-RF PREDICTION (PRIMARY)
            # ===========================================
            if 'aa_rf' in self.models:
                print("[ADVANCED] Using AA-RF (Novel Hybrid Algorithm)")
                aa_rf_result = self._predict_aa_rf(features_arr[0])
            else:
                print("[ADVANCED] Using RF+ISO Hybrid (Fallback)")
                aa_rf_result = self._predict_rf_iso_hybrid(features_arr[0])
            
            # ===========================================
            # PHASE 3: ENSEMBLE ISOLATION FOREST
            # ===========================================
            ensemble_if_result = self._predict_ensemble_if(features_arr[0])
            
            # ===========================================
            # PHASE 4: ZERO-DAY DETECTION
            # ===========================================
            zero_day_result = self._predict_zero_day(features_arr[0])
            
            # ===========================================
            # PHASE 5: XAI EXPLAINABILITY
            # ===========================================
            xai_result = self._explain_prediction(features_arr[0], aa_rf_result)
            
            # ===========================================
            # COMBINE RESULTS
            # ===========================================
            final_prediction = self._combine_predictions(
                aa_rf_result,
                ensemble_if_result,
                zero_day_result,
                xai_result
            )
            
            return final_prediction
            
        except Exception as e:
            print(f"[ADVANCED] Prediction error: {e}")
            return {'error': str(e)}
    
    def _predict_aa_rf(self, features: np.ndarray) -> Dict:
        """AA-RF prediction (if available)."""
        aa_rf = self.models['aa_rf']
        
        # AA-RF returns comprehensive result
        proba = aa_rf.predict_proba(features)
        pred_idx = np.argmax(proba)
        confidence = float(np.max(proba))
        
        # Get label name safely
        if self.label_encoder:
            label = self.label_encoder.inverse_transform([pred_idx])[0]
        else:
            label = f"Class_{pred_idx}"
        
        # Get detailed AA-RF info
        try:
            details = aa_rf.decision_function_detailed(features)
        except:
            details = {'iso_score': 0, 'region_name': 'Unknown', 'alpha': 0.5}
        
        return {
            'prediction': str(label),
            'confidence': round(confidence * 100, 2),
            'method': 'AA-RF (Adaptive Hybrid)',
            'iso_score': details.get('iso_score', 0),
            'region': details.get('region_name', 'Unknown'),
            'alpha': details.get('alpha', 0.5)
        }
    
    def _predict_rf_iso_hybrid(self, features: np.ndarray) -> Dict:
        """Fallback: RF + ISO hybrid prediction."""
        rf = self.models['rf']
        iso = self.models['iso']
        
        # RF prediction
        rf_pred = rf.predict(features.reshape(1, -1))[0]
        rf_probs = rf.predict_proba(features.reshape(1, -1))[0]
        rf_conf = float(np.max(rf_probs))
        
        # Get label name safely
        if self.label_encoder:
            label = self.label_encoder.inverse_transform([int(rf_pred)])[0]
        else:
            label = f"Class_{rf_pred}"
        
        # ISO prediction
        iso_score = float(iso.decision_function(features.reshape(1, -1))[0])
        
        # Adaptive weighting
        if rf_conf > 0.90:
            alpha = 1.0
            method = "High Confidence RF"
        elif rf_conf < 0.60:
            alpha = 0.3
            method = "Low Confidence - ISO Guided"
        else:
            alpha = 0.6
            method = "Hybrid Ensemble"
        
        return {
            'prediction': str(label),
            'confidence': round(rf_conf * 100, 2),
            'method': f'RF+ISO Hybrid ({method})',
            'iso_score': round(iso_score, 4),
            'alpha': alpha
        }
    
    def _predict_ensemble_if(self, features: np.ndarray) -> Dict:
        """Ensemble Isolation Forest prediction."""
        if 'ensemble_if' in self.models:
            ensemble = self.models['ensemble_if']
            
            # Get scores from all 3 specialized IFs
            scores = ensemble.get_ensemble_scores(features)
            
            return {
                'temporal_score': scores.get('temporal', 0),
                'statistical_score': scores.get('statistical', 0),
                'protocol_score': scores.get('protocol', 0),
                'ensemble_score': scores.get('ensemble', 0),
                'is_anomaly': scores.get('is_anomaly', False)
            }
        else:
            # Fallback to single IF
            iso = self.models.get('iso')
            if iso:
                iso_score = float(iso.decision_function(features.reshape(1, -1))[0])
                is_anomaly = iso.predict(features.reshape(1, -1))[0] == -1
                
                return {
                    'ensemble_score': round(iso_score, 4),
                    'is_anomaly': bool(is_anomaly),
                    'note': 'Using single IF (Ensemble not available)'
                }
            return {}
    
    def _predict_zero_day(self, features: np.ndarray) -> Dict:
        """Zero-Day detection."""
        if 'zero_day' in self.models:
            detector = self.models['zero_day']
            
            result = detector.predict(features.reshape(1, -1))
            
            return {
                'is_zero_day': result.get('is_novel', False),
                'zero_day_confidence': result.get('confidence', 0),
                'novelty_score': result.get('novelty_score', 0)
            }
        else:
            # Heuristic fallback
            ensemble_if = self._predict_ensemble_if(features)
            iso_score = ensemble_if.get('ensemble_score', 0)
            
            # If very anomalous, flag as potential zero-day
            is_zero_day = iso_score < -0.35
            
            return {
                'is_zero_day': is_zero_day,
                'note': 'Heuristic detection (Zero-Day module not available)',
                'novelty_score': abs(min(0, iso_score))
            }
    
    def _explain_prediction(self, features: np.ndarray, prediction: Dict) -> Dict:
        """Generate SHAP-based explanation."""
        if 'xai' in self.models and 'rf' in self.models:
            try:
                explainer = self.models['xai']
                rf = self.models['rf']
                
                # Generate SHAP values
                shap_values = explainer.explain(rf, features.reshape(1, -1))
                
                # Get top 5 contributing features
                top_features = shap_values.get('top_features', [])[:5]
                
                return {
                    'shap_available': True,
                    'top_features': top_features,
                    'explanation': f"Top contributor: {top_features[0]['name'] if top_features else 'N/A'}"
                }
            except Exception as e:
                print(f"[ADVANCED] SHAP error: {e}")
                return {'shap_available': False}
        
        return {'shap_available': False}
    
    def _combine_predictions(self, aa_rf: Dict, ensemble_if: Dict, 
                           zero_day: Dict, xai: Dict) -> Dict:
        """
        Combine all predictions into final result matching frontend expectations.
        """
        # Extract primary prediction from AA-RF
        rf_prediction = aa_rf.get('prediction', 'Unknown')
        rf_confidence = aa_rf.get('confidence', 0)
        
        # Extract anomaly info from Ensemble IF
        iso_anomaly = ensemble_if.get('is_anomaly', False)
        iso_score = ensemble_if.get('ensemble_score', aa_rf.get('iso_score', 0))
        
        # Determine risk level
        is_attack = 'BENIGN' not in str(rf_prediction).upper()
        is_zero_day = zero_day.get('is_zero_day', False)
        
        # Calculate risk score
        if is_zero_day:
            risk_score = max(75, rf_confidence)
            risk_level = "High"
        elif is_attack and rf_confidence > 80:
            risk_score = rf_confidence
            risk_level = "Critical"
        elif is_attack and rf_confidence > 50:
            risk_score = rf_confidence
            risk_level = "High"
        elif iso_anomaly:
            risk_score = 50
            risk_level = "Medium"
        else:
            risk_score = max(0, rf_confidence - 50) if is_attack else (100 - rf_confidence) / 2
            risk_level = "Low"
        
        # Build comprehensive result (MATCHES FRONTEND EXPECTATIONS)
        result = {
            # Primary prediction (what frontend expects)
            'rf_prediction': rf_prediction,
            'rf_confidence': rf_confidence,
            
            # Anomaly detection
            'iso_anomaly': iso_anomaly,
            'iso_score': round(iso_score, 4),
            
            # Risk assessment
            'risk_level': risk_level,
            'risk_score': round(risk_score, 1),
            
            # Model info
            'method': aa_rf.get('method', 'Hybrid'),
            'alpha': aa_rf.get('alpha', 0.5),
            
            # Advanced features
            'algorithms_used': {
                'aa_rf': 'aa_rf' in self.models,
                'ensemble_if': 'ensemble_if' in self.models,
                'zero_day': 'zero_day' in self.models,
                'xai': xai.get('shap_available', False)
            },
            
            # Ensemble IF details
            'ensemble_if_scores': {
                'temporal': ensemble_if.get('temporal_score'),
                'statistical': ensemble_if.get('statistical_score'),
                'protocol': ensemble_if.get('protocol_score'),
                'ensemble': ensemble_if.get('ensemble_score')
            } if 'temporal_score' in ensemble_if else None,
            
            # Zero-Day detection
            'zero_day_detection': {
                'is_zero_day': is_zero_day,
                'confidence': zero_day.get('zero_day_confidence'),
                'novelty_score': zero_day.get('novelty_score')
            } if is_zero_day else None,
            
            # XAI explanation
            'explanation': xai.get('top_features') if xai.get('shap_available') else None
        }
        
        return result


# Global instance
_prediction_service = None

def get_prediction_service() -> AdvancedPredictionService:
    """Get or create prediction service singleton."""
    global _prediction_service
    if _prediction_service is None:
        _prediction_service = AdvancedPredictionService()
    return _prediction_service


def predict_advanced(features: List[float]) -> Dict[str, Any]:
    """
    Main prediction function showcasing all algorithms.
    
    This is the function that should be called from app.py endpoints.
    It uses:
    - AA-RF (Adaptive Anomaly-Guided Random Forest)
    - Ensemble Isolation Forest (3 specialized detectors)
    - Zero-Day Detector (One-Class SVM)
    - XAI/SHAP (Explainability)
    
    Args:
        features: 78-dimensional CIC-IDS2017 feature vector
        
    Returns:
        Comprehensive prediction with all algorithm results
    """
    service = get_prediction_service()
    return service.predict(features)
