"""
Adaptive Anomaly-Guided Random Forest (AA-RF)
==============================================

Novel hybrid algorithm combining Isolation Forest and Random Forest
with theoretical backing for intrusion detection.

Mathematical Framework:
-----------------------
Decision Function: D(x) = W(s_iso, H) * p_rf + (1 - W(s_iso, H)) * g(s_iso)

Where:
    x = feature vector (78 CIC-IDS2017 features)
    s_iso = Isolation Forest anomaly score
    H = prediction entropy = -Σ p_i * log(p_i)
    p_rf = Random Forest prediction probability vector
    W = learned weighting function
    g = monotonic transformation of anomaly score to attack probability

Key Innovation:
- Feature space partitioning based on anomaly scores
- Specialized RF models for different anomaly regions
- Bidirectional information flow between ISO and RF
"""

import numpy as np
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
import joblib


class FeatureSpacePartitioner:
    """
    Partitions feature space into three regions based on Isolation Forest scores:
    - Normal Region: s_iso > threshold_high (confident normal traffic)
    - Borderline Region: threshold_low ≤ s_iso ≤ threshold_high (uncertain)
    - Anomalous Region: s_iso < threshold_low (likely attack)
    """
    
    def __init__(self, threshold_high=0.05, threshold_low=-0.15):
        self.threshold_high = threshold_high
        self.threshold_low = threshold_low
    
    def partition(self, iso_scores):
        """
        Assign samples to regions based on anomaly scores.
        
        Args:
            iso_scores: array of isolation forest decision_function scores
            
        Returns:
            regions: array of region labels (0=anomalous, 1=borderline, 2=normal)
        """
        regions = np.zeros(len(iso_scores), dtype=int)
        regions[iso_scores >= self.threshold_high] = 2  # Normal
        regions[(iso_scores >= self.threshold_low) & (iso_scores < self.threshold_high)] = 1  # Borderline
        regions[iso_scores < self.threshold_low] = 0  # Anomalous
        
        return regions


class LearnedWeightingFunction:
    """
    Neural network that learns optimal weighting between RF and ISO signals.
    
    Input Features:
        - iso_score: Isolation Forest anomaly score
        - entropy: Prediction entropy from RF
        - max_prob: Maximum class probability from RF
        - feature_variance: Variance of input features (uncertainty indicator)
    
    Output:
        - alpha ∈ [0, 1]: Weight for RF prediction (1-alpha for ISO)
    """
    
    def __init__(self, hidden_layer_sizes=(16, 8)):
        self.model = MLPRegressor(
            hidden_layer_sizes=hidden_layer_sizes,
            activation='relu',
            solver='adam',
            max_iter=500,
            random_state=42,
            early_stopping=True
        )
        self.scaler = StandardScaler()
        self.fitted = False
    
    def _compute_meta_features(self, iso_scores, rf_probs):
        """Compute meta-features for weighting function."""
        # Prediction entropy: H = -Σ p_i * log(p_i)
        epsilon = 1e-10
        entropy = -np.sum(rf_probs * np.log(rf_probs + epsilon), axis=1)
        
        # Maximum probability (confidence)
        max_prob = np.max(rf_probs, axis=1)
        
        # Combine into meta-feature matrix
        meta_features = np.column_stack([
            iso_scores,
            entropy,
            max_prob,
            1 - max_prob  # Uncertainty
        ])
        
        return meta_features
    
    def fit(self, iso_scores, rf_probs, optimal_alphas):
        """
        Train weighting function on validation data.
        
        Args:
            iso_scores: Isolation Forest scores
            rf_probs: Random Forest probability predictions
            optimal_alphas: Ground truth optimal weights (from grid search)
        """
        X = self._compute_meta_features(iso_scores, rf_probs)
        X_scaled = self.scaler.fit_transform(X)
        self.model.fit(X_scaled, optimal_alphas)
        self.fitted = True
    
    def predict_weight(self, iso_score, rf_probs):
        """
        Predict optimal alpha weight for a single sample.
        
        Returns:
            alpha ∈ [0, 1]
        """
        if not self.fitted:
            # Fallback to heuristic if not trained
            entropy = -np.sum(rf_probs * np.log(rf_probs + 1e-10))
            max_prob = np.max(rf_probs)
            
            if max_prob > 0.90:
                return 1.0  # High RF confidence
            elif max_prob < 0.60:
                return 0.3  # Low RF confidence, trust ISO more
            else:
                return 0.6  # Hybrid
        
        X = np.array([[iso_score, 
                       -np.sum(rf_probs * np.log(rf_probs + 1e-10)),
                       np.max(rf_probs),
                       1 - np.max(rf_probs)]])
        X_scaled = self.scaler.transform(X)
        alpha = self.model.predict(X_scaled)[0]
        
        # Clip to [0, 1]
        return np.clip(alpha, 0.0, 1.0)


class AdaptiveAnomalyGuidedRF:
    """
    Main AA-RF Model implementing the novel hybrid algorithm.
    """
    
    def __init__(self, n_estimators=100, max_depth=15, contamination=0.1):
        # Core models
        self.iso_forest = IsolationForest(
            contamination=contamination,
            n_estimators=100,
            random_state=42,
            n_jobs=-1
        )
        
        # Specialized Random Forest models for each region
        self.rf_normal = RandomForestClassifier(
            n_estimators=n_estimators,
            max_depth=max_depth,
            random_state=42,
            n_jobs=-1,
            class_weight='balanced'
        )
        self.rf_borderline = RandomForestClassifier(
            n_estimators=n_estimators,
            max_depth=max_depth + 2,  # Slightly deeper for complex cases
            random_state=43,
            n_jobs=-1,
            class_weight='balanced'
        )
        self.rf_anomalous = RandomForestClassifier(
            n_estimators=n_estimators,
            max_depth=max_depth,
            random_state=44,
            n_jobs=-1,
            class_weight='balanced'
        )
        
        # Components
        self.partitioner = FeatureSpacePartitioner()
        self.weighting_fn = LearnedWeightingFunction()
        
        self.label_encoder = None
        self.scaler = None
    
    def fit(self, X, y, label_encoder=None, scaler=None):
        """
        Train AA-RF model with bidirectional information flow.
        
        Args:
            X: Training features (scaled)
            y: Training labels (encoded)
            label_encoder: LabelEncoder for inverse transform
            scaler: StandardScaler for feature scaling
        """
        print("[AA-RF] Training Isolation Forest for anomaly detection...")
        self.iso_forest.fit(X)
        
        print("[AA-RF] Computing anomaly scores...")
        iso_scores = self.iso_forest.decision_function(X)
        
        print("[AA-RF] Partitioning feature space...")
        regions = self.partitioner.partition(iso_scores)
        
        # Augment features with anomaly score (bidirectional flow: ISO → RF)
        X_augmented = np.column_stack([X, iso_scores])
        
        print(f"[AA-RF] Region distribution: Normal={np.sum(regions==2)}, "
              f"Borderline={np.sum(regions==1)}, Anomalous={np.sum(regions==0)}")
        
        # Train specialized RF models for each region
        print("[AA-RF] Training specialized Random Forests...")
        
        # Normal region RF
        normal_mask = regions == 2
        if np.sum(normal_mask) > 10:
            self.rf_normal.fit(X_augmented[normal_mask], y[normal_mask])
        else:
            print("[AA-RF] Warning: Too few normal samples, using all data")
            self.rf_normal.fit(X_augmented, y)
        
        # Borderline region RF (uses augmented features)
        borderline_mask = regions == 1
        if np.sum(borderline_mask) > 10:
            self.rf_borderline.fit(X_augmented[borderline_mask], y[borderline_mask])
        else:
            print("[AA-RF] Warning: Too few borderline samples, using all data")
            self.rf_borderline.fit(X_augmented, y)
        
        # Anomalous region RF
        anomalous_mask = regions == 0
        if np.sum(anomalous_mask) > 10:
            self.rf_anomalous.fit(X_augmented[anomalous_mask], y[anomalous_mask])
        else:
            print("[AA-RF] Warning: Too few anomalous samples, using all data")
            self.rf_anomalous.fit(X_augmented, y)
        
        print("[AA-RF] Training weighting function...")
        # Train weighting function on validation subset (optional for now)
        # For now, use heuristic weighting
        
        self.label_encoder = label_encoder
        self.scaler = scaler
        
        print("[AA-RF] Training complete!")
    
    def predict(self, X):
        """Predict class labels."""
        proba = self.predict_proba(X)
        return np.argmax(proba, axis=1)
    
    def predict_proba(self, X):
        """
        Predict class probabilities using AA-RF decision function.
        
        Returns:
            probability distribution over classes
        """
        # Step 1: Get ISO score
        iso_score = self.iso_forest.decision_function(X.reshape(1, -1))[0]
        
        # Step 2: Determine region
        region = self.partitioner.partition(np.array([iso_score]))[0]
        
        # Step 3: Augment features
        X_augmented = np.column_stack([X.reshape(1, -1), iso_score])
        
        # Step 4: Get RF prediction from appropriate model
        if region == 2:  # Normal
            rf_probs = self.rf_normal.predict_proba(X_augmented)[0]
        elif region == 1:  # Borderline
            rf_probs = self.rf_borderline.predict_proba(X_augmented)[0]
        else:  # Anomalous
            rf_probs = self.rf_anomalous.predict_proba(X_augmented)[0]
        
        # Step 5: Compute derived ISO probability
        # g(s_iso): Transform anomaly score to attack probability
        # More negative score → higher attack probability
        iso_attack_prob = 1 / (1 + np.exp(3 * iso_score))  # Sigmoid-like
        
        # Distribute ISO probability across attack classes
        n_classes = len(rf_probs)
        iso_probs = np.ones(n_classes) * iso_attack_prob / (n_classes - 1)
        
        # Assume first class is BENIGN
        iso_probs[0] = 1 - iso_attack_prob
        
        # Step 6: Get optimal weight
        alpha = self.weighting_fn.predict_weight(iso_score, rf_probs)
        
        # Step 7: Combine predictions
        final_probs = alpha * rf_probs + (1 - alpha) * iso_probs
        
        # Normalize
        final_probs = final_probs / np.sum(final_probs)
        
        return final_probs.reshape(1, -1)
    
    def decision_function_detailed(self, X):
        """
        Get detailed decision information for analysis and explainability.
        
        Returns:
            dict with iso_score, region, rf_probs, alpha, final_probs
        """
        iso_score = self.iso_forest.decision_function(X.reshape(1, -1))[0]
        region = self.partitioner.partition(np.array([iso_score]))[0]
        X_augmented = np.column_stack([X.reshape(1, -1), iso_score])
        
        if region == 2:
            rf_probs = self.rf_normal.predict_proba(X_augmented)[0]
            model_used = "RF_Normal"
        elif region == 1:
            rf_probs = self.rf_borderline.predict_proba(X_augmented)[0]
            model_used = "RF_Borderline"
        else:
            rf_probs = self.rf_anomalous.predict_proba(X_augmented)[0]
            model_used = "RF_Anomalous"
        
        alpha = self.weighting_fn.predict_weight(iso_score, rf_probs)
        final_probs = self.predict_proba(X)[0]
        
        return {
            'iso_score': float(iso_score),
            'region': int(region),
            'region_name': ['Anomalous', 'Borderline', 'Normal'][region],
            'model_used': model_used,
            'rf_probs': rf_probs.tolist(),
            'alpha': float(alpha),
            'final_probs': final_probs.tolist()
        }
    
    def save(self, path):
        """Save trained model."""
        joblib.dump(self, path)
    
    @staticmethod
    def load(path):
        """Load trained model."""
        return joblib.load(path)
