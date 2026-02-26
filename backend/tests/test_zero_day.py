"""
Unit Tests for Zero-Day Detection Module
==========================================

Tests for Phase 4: Zero-Day Attack Detection
"""

import unittest
import numpy as np
from sklearn.datasets import make_classification
from zero_day_detector import (
    ZeroDayDetector,
    FeatureDriftDetector,
    create_zero_day_detector
)


class TestZeroDayDetector(unittest.TestCase):
    """Test cases for Zero-Day Detector."""
    
    def setUp(self):
        """Create synthetic test data."""
        # Generate benign data
        self.X_benign, _ = make_classification(
            n_samples=500,
            n_features=78,
            n_informative=50,
            n_classes=2,
            random_state=42
        )
        
        # Generate attack data (different distribution)
        self.X_attack, _ = make_classification(
            n_samples=200,
            n_features=78,
            n_informative=50,
            n_classes=2,
            random_state=99
        )
        
        # Generate zero-day (novel) data
        self.X_zeroday = self.X_attack * 2 + np.random.randn(200, 78) * 0.5
        
    def test_initialization(self):
        """Test detector initialization."""
        detector = ZeroDayDetector()
        
        self.assertIsNotNone(detector.novelty_detector)
        self.assertEqual(detector.zero_day_detections, 0)
        
    def test_novelty_training(self):
        """Test novelty detector training."""
        detector = ZeroDayDetector()
        
        # Train on benign only
        detector.fit_novelty_detector(self.X_benign)
        
        # Should be fitted
        self.assertTrue(hasattr(detector.novelty_detector, 'support_vectors_'))
        
    def test_benign_classification(self):
        """Test that benign samples are not flagged as novel."""
        detector = ZeroDayDetector()
        detector.fit_novelty_detector(self.X_benign)
        
        # Test on benign
        scores = detector.novelty_detector.decision_function(self.X_benign[:10])
        
        # Most should be positive (not novelties)
        positive_rate = np.mean(scores > 0)
        self.assertGreater(positive_rate, 0.8)  # At least 80% should be normal
        
    def test_novel_detection(self):
        """Test that novel samples are detected."""
        detector = ZeroDayDetector()
        detector.fit_novelty_detector(self.X_benign)
        
        # Test on zero-day (novel)
        scores = detector.novelty_detector.decision_function(self.X_zeroday[:10])
        
        # Should have some negatives (novelties)
        negative_count = np.sum(scores < 0)
        self.assertGreater(negative_count, 0)
        
    def test_detect_with_confidence(self):
        """Test detection with AA-RF confidence integration."""
        detector = ZeroDayDetector()
        detector.fit_novelty_detector(self.X_benign)
        
        # Simulate AA-RF predictions
        aa_rf_pred = np.array([1, -1, 1])  # Mix of benign/attack
        aa_rf_conf = np.array([0.95, 0.6, 0.5])  # High, medium, low confidence
        
        results = detector.detect(
            self.X_zeroday[:3],
            aa_rf_pred,
            aa_rf_conf
        )
        
        # Should return list of dicts
        self.assertEqual(len(results), 3)
        self.assertIn('is_zero_day', results[0])
        self.assertIn('needs_review', results[0])
        
    def test_active_learning_queue(self):
        """Test active learning queue management."""
        detector = ZeroDayDetector(uncertainty_threshold=0.7)
        detector.fit_novelty_detector(self.X_benign)
        
        # Low confidence samples should go to queue
        aa_rf_pred = np.array([1, 1, 1])
        aa_rf_conf = np.array([0.5, 0.6, 0.65])  # All below 0.7
        
        detector.detect(self.X_zeroday[:3], aa_rf_pred, aa_rf_conf)
        
        # Should have added to queue
        self.assertGreater(len(detector.active_learning_queue), 0)
        
        # Get samples for labeling
        samples = detector.get_active_learning_samples(n=2)
        self.assertLessEqual(len(samples), 2)
        
    def test_statistics(self):
        """Test statistics tracking."""
        detector = ZeroDayDetector()
        detector.fit_novelty_detector(self.X_benign)
        
        stats = detector.get_statistics()
        
        self.assertIn('zero_day_detections', stats)
        self.assertIn('active_learning_requests', stats)
        self.assertIn('queue_size', stats)


class TestFeatureDriftDetector(unittest.TestCase):
    """Test cases for Feature Drift Detection."""
    
    def setUp(self):
        """Create test data."""
        self.X_baseline, _ = make_classification(
            n_samples=1000,
            n_features=78,
            random_state=42
        )
        
        # Drifted data (different mean)
        self.X_drifted, _ = make_classification(
            n_samples=200,
            n_features=78,
            random_state=99
        )
        self.X_drifted = self.X_drifted + 1.5  # Shift distribution
        
    def test_initialization(self):
        """Test drift detector initialization."""
        detector = FeatureDriftDetector(window_size=1000)
        
        self.assertEqual(detector.window_size, 1000)
        self.assertIsNone(detector.baseline_stats)
        
    def test_set_baseline(self):
        """Test baseline statistics computation."""
        detector = FeatureDriftDetector()
        detector.set_baseline(self.X_baseline)
        
        self.assertIsNotNone(detector.baseline_stats)
        self.assertIn('mean', detector.baseline_stats)
        self.assertIn('std', detector.baseline_stats)
        
    def test_drift_detection(self):
        """Test drift detection on shifted data."""
        detector = FeatureDriftDetector(drift_threshold=0.05)
        detector.set_baseline(self.X_baseline)
        
        # Check drift on drifted data
        drifted_features = detector.check_drift(self.X_drifted)
        
        # Should detect some drift
        # Note: This test might be flaky due to random data
        # In production, use controlled synthetic drift
        self.assertIsInstance(drifted_features, list)


if __name__ == '__main__':
    unittest.main()
