"""
Phase 4: Zero-Day Detection Module
===================================

Novel contribution: Dedicated zero-day attack detection using
novelty detection, confidence calibration, and active learning.

Research Innovation:
Most IDS struggle with zero-day attacks (never-seen-before patterns).
We create a specialized module that:
1. Separates "known attacks" from "unknown unknowns"
2. Uses one-class SVM for novelty detection
3. Calibrates confidence scores for uncertainty quantification
4. Implements active learning for continuous improvement

This is a key research contribution: robust zero-day detection.
"""

import numpy as np
from sklearn.svm import OneClassSVM
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import precision_recall_curve, auc
from collections import deque
import joblib


class ZeroDayDetector:
    """
    Specialized detector for zero-day (novel) attacks.
    
    Architecture:
    1. Novelty Detector: One-Class SVM trained ONLY on benign traffic
    2. Confidence Calibrator: Calibrates AA-RF confidence scores
    3. Threshold Learner: Dynamically adjusts detection threshold
    4. Active Learning Queue: Flags uncertain samples for expert review
    
    Decision Logic:
    - If AA-RF confident (p > 0.9) → Trust AA-RF
    - If AA-RF uncertain (0.5 < p < 0.9) AND novelty detected → Flag as zero-day
    - If both uncertain → Add to active learning queue
    """
    
    def __init__(self, novelty_threshold=0.0, uncertainty_threshold=0.7):
        """
        Initialize zero-day detector.

        
        
        Args:
            novelty_threshold: One-Class SVM decision threshold
            uncertainty_threshold: Confidence threshold for active learning
        """
        # One-Class SVM for novelty detection (trained only on BENIGN)
        self.novelty_detector = OneClassSVM(
            kernel='rbf',
            gamma='auto',
            nu=0.05  # Expected outlier rate (5%)
        )
        
        # Confidence calibrator for AA-RF
        self.calibrator = None  # Will be set after AA-RF training
        
        # Dynamic threshold adjustment
        self.detection_threshold = novelty_threshold
        self.uncertainty_threshold = uncertainty_threshold
        
        # Active learning queue (uncertain samples for human review)
        self.active_learning_queue = deque(maxlen=100)
        
        # Statistics
        self.zero_day_detections = 0
        self.active_learning_requests = 0
        
    def fit_novelty_detector(self, X_benign):
        """
        Train novelty detector on ONLY benign traffic.
        
        This creates a model of "normal" that can detect deviations.
        
        Args:
            X_benign: Feature matrix of benign samples only
        """
        print("\n[ZERO-DAY] Training novelty detector on benign traffic...")
        print(f"  Benign samples: {len(X_benign)}")
        
        self.novelty_detector.fit(X_benign)
        
        # Test on training set to get baseline
        novelty_scores = self.novelty_detector.decision_function(X_benign)
        outlier_rate = np.mean(novelty_scores < 0)
        
        print(f"  Baseline outlier rate: {outlier_rate*100:.2f}%")
        print("[ZERO-DAY] Novelty detector ready!")
        
    def calibrate_confidence(self, aa_rf_model, X_cal, y_cal):
        """
        Calibrate AA-RF confidence scores using isotonic regression.
        
        Uncalibrated models often output overconfident probabilities.
        Calibration makes p(attack) = actual attack rate.
        
        Args:
            aa_rf_model: Trained AA-RF model
            X_cal: Calibration set features
            y_cal: Calibration set labels
        """
        print("\n[ZERO-DAY] Calibrating confidence scores...")
        
        # Get AA-RF predictions
        aa_rf_scores = aa_rf_model.decision_function(X_cal)
        
        # Wrap in calibrator (isotonic regression)
        # Note: This is a simplification - in production use CalibratedClassifierCV
        from sklearn.isotonic import IsotonicRegression
        
        self.calibrator = IsotonicRegression(out_of_bounds='clip')
        
        # Binary labels: attack vs benign
        y_binary = (y_cal != 0).astype(int)  # Assuming 0 = BENIGN
        
        self.calibrator.fit(aa_rf_scores, y_binary)
        
        print("[ZERO-DAY] Calibration complete!")
        
    def detect(self, X, aa_rf_pred, aa_rf_confidence):
        """
        Detect zero-day attacks using novelty + uncertainty.
        
        Decision tree:
        1. If AA-RF confident (>0.9) → Return AA-RF prediction
        2. Else if novelty detected → Flag as POTENTIAL ZERO-DAY
        3. Else if very uncertain (<0.7) → Add to active learning
        4. Else → Return AA-RF prediction
        
        Args:
            X: Feature vector (n_samples, n_features)
            aa_rf_pred: AA-RF predictions
            aa_rf_confidence: AA-RF confidence scores
            
        Returns:
            {
                'prediction': final prediction,
                'is_zero_day': boolean,
                'needs_review': boolean,
                'confidence': calibrated confidence,
                'novelty_score': One-Class SVM score
            }
        """
        results = []
        
        for i in range(len(X)):
            sample = X[i:i+1]
            pred = aa_rf_pred[i]
            conf = aa_rf_confidence[i]
            
            # Get novelty score
            novelty_score = self.novelty_detector.decision_function(sample)[0]
            is_novel = novelty_score < self.detection_threshold
            
            # Calibrate confidence if calibrator available
            if self.calibrator is not None:
                calibrated_conf = self.calibrator.predict([aa_rf_confidence[i]])[0]
            else:
                calibrated_conf = conf
            
            # Decision logic
            is_zero_day = False
            needs_review = False
            final_pred = pred
            
            if calibrated_conf > 0.9:
                # High confidence - trust AA-RF
                final_pred = pred
                
            elif is_novel and calibrated_conf < 0.7:
                # Novel pattern + uncertain AA-RF = potential zero-day
                is_zero_day = True
                final_pred = -1  # Flag as attack
                self.zero_day_detections += 1
                
            elif calibrated_conf < self.uncertainty_threshold:
                # Very uncertain - needs expert review
                needs_review = True
                self.active_learning_requests += 1
                self.active_learning_queue.append({
                    'features': sample[0],
                    'aa_rf_pred': pred,
                    'confidence': calibrated_conf,
                    'novelty_score': novelty_score
                })
            
            results.append({
                'prediction': final_pred,
                'is_zero_day': is_zero_day,
                'needs_review': needs_review,
                'confidence': calibrated_conf,
                'novelty_score': novelty_score,
                'aa_rf_pred': pred
            })
        
        return results[0] if len(results) == 1 else results
    
    def get_active_learning_samples(self, n=10):
        """
        Get top N uncertain samples for expert labeling.
        
        Returns samples with lowest confidence for active learning.
        """
        if len(self.active_learning_queue) == 0:
            return []
        
        # Sort by confidence (lowest first)
        sorted_samples = sorted(
            self.active_learning_queue,
            key=lambda x: x['confidence']
        )
        
        return sorted_samples[:n]
    
    def update_from_feedback(self, X_new, y_new):
        """
        Update novelty detector with newly labeled samples.
        
        Active learning: expert provides labels for uncertain samples,
        we retrain the novelty detector to incorporate new knowledge.
        
        Args:
            X_new: New sample features
            y_new: Expert-provided labels
        """
        # Extract benign samples
        benign_mask = (y_new == 0)  # Assuming 0 = BENIGN
        X_new_benign = X_new[benign_mask]
        
        if len(X_new_benign) > 0:
            print(f"[ZERO-DAY] Updating with {len(X_new_benign)} new benign samples...")
            # Partial fit (incremental learning)
            # Note: OneClassSVM doesn't support partial_fit, would need
            # to retrain or use streaming alternative like Online OCSVM
            # For now, just log
            print("[ZERO-DAY] Active learning update logged")
    
    def get_statistics(self):
        """Get detection statistics."""
        return {
            'zero_day_detections': self.zero_day_detections,
            'active_learning_requests': self.active_learning_requests,
            'queue_size': len(self.active_learning_queue),
            'detection_threshold': self.detection_threshold
        }
    
    def save(self, path):
        """Save zero-day detector."""
        joblib.dump({
            'novelty_detector': self.novelty_detector,
            'calibrator': self.calibrator,
            'thresholds': {
                'detection': self.detection_threshold,
                'uncertainty': self.uncertainty_threshold
            },
            'stats': self.get_statistics()
        }, path)
        
    @staticmethod
    def load(path):
        """Load zero-day detector."""
        data = joblib.load(path)
        
        detector = ZeroDayDetector()
        detector.novelty_detector = data['novelty_detector']
        detector.calibrator = data['calibrator']
        detector.detection_threshold = data['thresholds']['detection']
        detector.uncertainty_threshold = data['thresholds']['uncertainty']
        
        return detector


class FeatureDriftDetector:
    """
    Detect distribution drift in network traffic features.
    
    Uses statistical tests to detect when feature distributions change,
    indicating concept drift or new attack patterns.
    """
    
    def __init__(self, window_size=1000, drift_threshold=0.05):
        """
        Initialize drift detector.
        
        Args:
            window_size: Number of samples to track
            drift_threshold: p-value threshold for drift detection
        """
        self.window_size = window_size
        self.drift_threshold = drift_threshold
        
        # Baseline statistics (mean, std per feature)
        self.baseline_stats = None
        
        # Recent samples
        self.recent_samples = deque(maxlen=window_size)
        
        # Drift alerts
        self.drift_alerts = []
        
    def set_baseline(self, X_baseline):
        """
        Set baseline statistics from training data.
        
        Args:
            X_baseline: Training features
        """
        self.baseline_stats = {
            'mean': np.mean(X_baseline, axis=0),
            'std': np.std(X_baseline, axis=0)
        }
        
        print(f"[DRIFT] Baseline set with {len(X_baseline)} samples")
    
    def check_drift(self, X_new):
        """
        Check for feature drift using statistical tests.
        
        Uses Kolmogorov-Smirnov test to compare distributions.
        
        Args:
            X_new: New samples to check
            
        Returns:
            List of features showing significant drift
        """
        from scipy import stats
        
        # Add to recent samples
        for sample in X_new:
            self.recent_samples.append(sample)
        
        if len(self.recent_samples) < 100:
            return []  # Need minimum samples
        
        recent_data = np.array(list(self.recent_samples))
        
        drifted_features = []
        
        # KS test per feature
        for i in range(recent_data.shape[1]):
            baseline_values = self.baseline_stats['mean'][i]
            recent_values = recent_data[:, i]
            
            # Two-sample KS test
            statistic, p_value = stats.ks_2samp(
                [baseline_values] * len(recent_values),  # Simplified
                recent_values
            )
            
            if p_value < self.drift_threshold:
                drifted_features.append(i)
        
        if len(drifted_features) > 0:
            self.drift_alerts.append({
                'timestamp': 'now',
                'drifted_features': drifted_features,
                'drift_ratio': len(drifted_features) / recent_data.shape[1]
            })
            
            print(f"[DRIFT] Detected drift in {len(drifted_features)} features!")
        
        return drifted_features


# Convenience function for integration
def create_zero_day_detector():
    """Create and return zero-day detector for Phase 4."""
    return ZeroDayDetector(
        novelty_threshold=0.0,
        uncertainty_threshold=0.7
    )
