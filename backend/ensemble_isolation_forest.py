"""
Ensemble Isolation Forest for Multi-Level Anomaly Detection
=============================================================

Novel contribution: Feature-specialized ensemble of Isolation Forests
- Temporal IF: Time-based features (IAT, duration, packet rates)
- Statistical IF: Distribution features (packet length statistics)
- Protocol IF: Network protocol features (TCP flags, headers)

Research Innovation:
Instead of a single monolithic Isolation Forest, we train multiple
specialized models on different feature subsets. This allows each model
to become an expert in its domain, improving detection of specific
attack types while reducing false positives through ensemble consensus.
"""

import numpy as np
from sklearn.ensemble import IsolationForest
from collections import defaultdict
import joblib
import os

# CIC-IDS2017 Feature Groups
FEATURE_GROUPS = {
    'temporal': [
        'Flow Duration', 'Flow IAT Mean', 'Flow IAT Std', 'Flow IAT Max', 'Flow IAT Min',
        'Fwd IAT Total', 'Fwd IAT Mean', 'Fwd IAT Std', 'Fwd IAT Max', 'Fwd IAT Min',
        'Bwd IAT Total', 'Bwd IAT Mean', 'Bwd IAT Std', 'Bwd IAT Max', 'Bwd IAT Min',
        'Fwd Packets/s', 'Bwd Packets/s', 'Flow Packets/s', 'Flow Bytes/s',
        'Active Mean', 'Active Std', 'Active Max', 'Active Min',
        'Idle Mean', 'Idle Std', 'Idle Max', 'Idle Min'
    ],
    'statistical': [
        'Total Fwd Packets', 'Total Backward Packets', 'Total Length of Fwd Packets',
        'Total Length of Bwd Packets', 'Fwd Packet Length Max', 'Fwd Packet Length Min',
        'Fwd Packet Length Mean', 'Fwd Packet Length Std', 'Bwd Packet Length Max',
        'Bwd Packet Length Min', 'Bwd Packet Length Mean', 'Bwd Packet Length Std',
        'Packet Length Mean', 'Packet Length Std', 'Packet Length Variance',
        'Min Packet Length', 'Max Packet Length', 'Average Packet Size',
        'Subflow Fwd Packets', 'Subflow Fwd Bytes', 'Subflow Bwd Packets', 'Subflow Bwd Bytes'
    ],
    'protocol': [
        'FIN Flag Count', 'SYN Flag Count', 'RST Flag Count', 'PSH Flag Count',
        'ACK Flag Count', 'URG Flag Count', 'CWE Flag Count', 'ECE Flag Count',
        'Down/Up Ratio', 'Fwd Header Length', 'Bwd Header Length',
        'Init_Win_bytes_forward', 'Init_Win_bytes_backward',
        'act_data_pkt_fwd', 'min_seg_size_forward'
    ]
}


class EnsembleIsolationForest:
    """
    Multi-Level Ensemble Anomaly Detection.
    
    Architecture:
    - 3 specialized Isolation Forest models
    - Each model focuses on different feature aspects
    - Weighted voting for final anomaly score
    - Per-model confidence estimation
    
    Benefits:
    - Higher accuracy on specific attack types
    - Interpretable: know which aspect is anomalous
    - Robust: consensus voting reduces false positives
    - Adaptive: can weight models based on recent performance
    """
    
    def __init__(self, contamination=0.1, n_estimators=100, random_state=42):
        """
        Initialize ensemble with 3 specialized IF models.
        
        Args:
            contamination: Expected proportion of anomalies
            n_estimators: Number of trees per IF model
            random_state: Random seed for reproducibility
        """
        # Create 3 specialized Isolation Forests
        self.models = {
            'temporal': IsolationForest(
                contamination=contamination,
                n_estimators=n_estimators,
                random_state=random_state,
                max_samples='auto',
                n_jobs=-1
            ),
            'statistical': IsolationForest(
                contamination=contamination,
                n_estimators=n_estimators,
                random_state=random_state + 1,
                max_samples='auto',
                n_jobs=-1
            ),
            'protocol': IsolationForest(
                contamination=contamination,
                n_estimators=n_estimators,
                random_state=random_state + 2,
                max_samples='auto',
                n_jobs=-1
            )
        }
        
        # Store feature indices for each group
        self.feature_indices = {}
        
        # Ensemble weights (learned from validation set or uniform)
        self.ensemble_weights = {
            'temporal': 0.35,      # Time-based attacks (DDoS, slowloris)
            'statistical': 0.30,   # Volume-based attacks (port scan, brute force)
            'protocol': 0.35       # Protocol attacks (SYN flood, malformed packets)
        }
        
        # Performance tracking for adaptive weighting
        self.model_accuracies = defaultdict(list)
        
        # Contamination tracking for dynamic adjustment
        self.contamination_history = []
        
    def _get_feature_indices(self, feature_names):
        """
        Map feature groups to column indices.
        
        Args:
            feature_names: List of all feature names
            
        Returns:
            Dict mapping model name to list of column indices
        """
        indices = {}
        
        for model_name, group_features in FEATURE_GROUPS.items():
            model_indices = []
            for feat in group_features:
                if feat in feature_names:
                    idx = feature_names.index(feat)
                    model_indices.append(idx)
            indices[model_name] = model_indices
            
        return indices
    
    def fit(self, X, y=None, feature_names=None):
        """
        Train each specialized IF on its feature subset.
        
        Args:
            X: Training data (n_samples, n_features)
            y: Labels (optional, for performance tracking)
            feature_names: List of feature names for indexing
            
        Returns:
            self
        """
        print("\n[ENSEMBLE-IF] Training Multi-Level Anomaly Detector...")
        print("="*60)
        
        # Get feature indices for each model
        if feature_names is not None:
            self.feature_indices = self._get_feature_indices(feature_names)
        else:
            # Assume features are in standard order
            self.feature_indices = {
                'temporal': list(range(0, 27)),
                'statistical': list(range(27, 49)),
                'protocol': list(range(49, X.shape[1]))
            }
        
        # Train each specialized model
        for model_name, model in self.models.items():
            feature_idx = self.feature_indices[model_name]
            X_subset = X[:, feature_idx]
            
            print(f"\n[{model_name.upper()} IF] Training on {len(feature_idx)} features...")
            print(f"  Features: {[feature_names[i] for i in feature_idx[:5]] if feature_names else feature_idx[:5]}...")
            
            model.fit(X_subset)
            
            # Calculate anomaly detection rate
            anomaly_scores = model.decision_function(X_subset)
            anomaly_rate = np.mean(anomaly_scores < 0)
            print(f"  Anomaly detection rate: {anomaly_rate*100:.2f}%")
        
        print("\n" + "="*60)
        print("[ENSEMBLE-IF] Training complete!")
        
        return self
    
    def predict(self, X):
        """
        Predict anomalies using ensemble voting.
        
        Args:
            X: Test data (n_samples, n_features)
            
        Returns:
            Array of predictions (-1 = anomaly, 1 = normal)
        """
        # Get predictions from each model
        predictions = {}
        for model_name, model in self.models.items():
            feature_idx = self.feature_indices[model_name]
            X_subset = X[:, feature_idx]
            predictions[model_name] = model.predict(X_subset)
        
        # Weighted voting
        ensemble_pred = np.zeros(X.shape[0])
        for model_name, pred in predictions.items():
            weight = self.ensemble_weights[model_name]
            ensemble_pred += weight * pred
        
        # Convert to {-1, 1}
        return np.sign(ensemble_pred)
    
    def decision_function(self, X):
        """
        Compute weighted anomaly scores.
        
        Args:
            X: Test data (n_samples, n_features)
            
        Returns:
            Array of anomaly scores (negative = anomaly)
        """
        # Get scores from each model
        scores = {}
        for model_name, model in self.models.items():
            feature_idx = self.feature_indices[model_name]
            X_subset = X[:, feature_idx]
            scores[model_name] = model.decision_function(X_subset)
        
        # Weighted average
        ensemble_score = np.zeros(X.shape[0])
        for model_name, score in scores.items():
            weight = self.ensemble_weights[model_name]
            ensemble_score += weight * score
        
        return ensemble_score
    
    def predict_with_decomposition(self, X, feature_names=None):
        """
        Predict with detailed breakdown of each model's contribution.
        
        This is the key research contribution: explainable ensemble decisions.
        
        Args:
            X: Test data (n_samples, n_features)
            feature_names: Optional list of feature names
            
        Returns:
            Dict with:
            - overall_score: Weighted ensemble score
            - model_scores: Per-model anomaly scores
            - model_predictions: Per-model predictions
            - top_features: Most anomalous features per model
            - agreement: How many models agree on anomaly
        """
        results = []
        
        for i in range(X.shape[0]):
            sample = X[i:i+1]
            
            # Get predictions from each model
            model_scores = {}
            model_preds = {}
            
            for model_name, model in self.models.items():
                feature_idx = self.feature_indices[model_name]
                X_subset = sample[:, feature_idx]
                
                score = model.decision_function(X_subset)[0]
                pred = model.predict(X_subset)[0]
                
                model_scores[model_name] = score
                model_preds[model_name] = pred
            
            # Compute weighted ensemble score
            ensemble_score = sum(
                self.ensemble_weights[name] * score 
                for name, score in model_scores.items()
            )
            
            # Check agreement (how many models predict anomaly)
            agreement = sum(1 for pred in model_preds.values() if pred == -1)
            
            # Identify top anomalous features per model
            top_features = self._identify_top_features(sample, feature_names)
            
            results.append({
                'overall_score': ensemble_score,
                'model_scores': model_scores,
                'model_predictions': model_preds,
                'agreement': agreement,
                'top_features': top_features,
                'is_anomaly': ensemble_score < 0
            })
        
        return results[0] if len(results) == 1 else results
    
    def _identify_top_features(self, X_sample, feature_names=None):
        """
        Identify which features contribute most to anomaly score.
        
        Returns top 3 features per model type.
        """
        top_features = {}
        
        for model_name, model in self.models.items():
            feature_idx = self.feature_indices[model_name]
            X_subset = X_sample[:, feature_idx]
            
            # Get per-feature deviation from normal (simple heuristic)
            # In a full implementation, use path-based importance or SHAP
            score = model.decision_function(X_subset)[0]
            
            if score < 0:  # Only if anomalous
                # Rank features by absolute value (simplified)
                feature_values = np.abs(X_subset[0])
                top_idx = np.argsort(feature_values)[::-1][:3]
                
                if feature_names:
                    top_feat_names = [feature_names[feature_idx[i]] for i in top_idx]
                else:
                    top_feat_names = [f"Feature_{feature_idx[i]}" for i in top_idx]
                
                top_features[model_name] = top_feat_names
            else:
                top_features[model_name] = []
        
        return top_features
    
    def update_weights(self, X_val, y_val):
        """
        Update ensemble weights based on validation performance.
        
        Adaptive weighting: models that perform better get higher weight.
        """
        from sklearn.metrics import f1_score
        
        print("\n[ENSEMBLE-IF] Updating ensemble weights based on validation set...")
        
        # Evaluate each model independently
        f1_scores = {}
        for model_name, model in self.models.items():
            feature_idx = self.feature_indices[model_name]
            X_subset = X_val[:, feature_idx]
            
            pred = model.predict(X_subset)
            # Convert continuous labels to binary (attack vs benign)
            y_binary = np.where(y_val == 0, 1, -1)  # Assuming 0=BENIGN
            
            f1 = f1_score(y_binary, pred, average='binary', pos_label=-1)
            f1_scores[model_name] = f1
            
            print(f"  {model_name}: F1={f1:.4f}")
        
        # Normalize to get weights
        total_f1 = sum(f1_scores.values())
        if total_f1 > 0:
            self.ensemble_weights = {
                name: score / total_f1 
                for name, score in f1_scores.items()
            }
        
        print(f"  New weights: {self.ensemble_weights}")
    
    def save(self, path):
        """Save ensemble to disk."""
        joblib.dump({
            'models': self.models,
            'feature_indices': self.feature_indices,
            'ensemble_weights': self.ensemble_weights
        }, path)
        print(f"[ENSEMBLE-IF] Saved to {path}")
    
    @staticmethod
    def load(path):
        """Load ensemble from disk."""
        data = joblib.load(path)
        
        ensemble = EnsembleIsolationForest()
        ensemble.models = data['models']
        ensemble.feature_indices = data['feature_indices']
        ensemble.ensemble_weights = data['ensemble_weights']
        
        print(f"[ENSEMBLE-IF] Loaded from {path}")
        return ensemble


# Convenience function for integration with model_engine.py
def train_ensemble_if(X_train, y_train, feature_names, contamination=0.1):
    """
    Train ensemble IF for Phase 3 integration.
    
    Args:
        X_train: Training features
        y_train: Training labels
        feature_names: List of CIC-IDS2017 feature names
        contamination: Expected anomaly rate
        
    Returns:
        Trained EnsembleIsolationForest
    """
    ensemble = EnsembleIsolationForest(contamination=contamination)
    ensemble.fit(X_train, y_train, feature_names)
    
    return ensemble
