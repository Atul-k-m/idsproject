"""
Unit Tests for Ensemble Isolation Forest
==========================================

Tests for Phase 3: Multi-Level Anomaly Detection
"""

import unittest
import numpy as np
from sklearn.datasets import make_classification
from ensemble_isolation_forest import (
    EnsembleIsolationForest, 
    FEATURE_GROUPS,
    train_ensemble_if
)
from adaptive_contamination import AdaptiveContamination


class TestEnsembleIsolationForest(unittest.TestCase):
    """Test cases for Ensemble IF."""
    
    def setUp(self):
        """Create synthetic test data."""
        # Generate 78-feature dataset (mimicking CIC-IDS2017)
        self.X_train, self.y_train = make_classification(
            n_samples=1000,
            n_features=78,
            n_informative=50,
            n_redundant=15,
            n_classes=2,
            random_state=42
        )
        
        self.X_test, self.y_test = make_classification(
            n_samples=200,
            n_features=78,
            n_informative=50,
            n_redundant=15,
            n_classes=2,
            random_state=43
        )
        
        # Feature names (simplified)
        self.feature_names = [f"Feature_{i}" for i in range(78)]
    
    def test_initialization(self):
        """Test ensemble initialization."""
        ensemble = EnsembleIsolationForest(contamination=0.1)
        
        self.assertIn('temporal', ensemble.models)
        self.assertIn('statistical', ensemble.models)
        self.assertIn('protocol', ensemble.models)
        
        # Check weights sum to (approximately) 1.0
        total_weight = sum(ensemble.ensemble_weights.values())
        self.assertAlmostEqual(total_weight, 1.0, places=2)
    
    def test_fit(self):
        """Test training on synthetic data."""
        ensemble = EnsembleIsolationForest()
        
        # Should not raise
        ensemble.fit(self.X_train, self.y_train, self.feature_names)
        
        # Check that feature indices are computed
        self.assertIn('temporal', ensemble.feature_indices)
        self.assertTrue(len(ensemble.feature_indices['temporal']) > 0)
    
    def test_predict(self):
        """Test predictions."""
        ensemble = EnsembleIsolationForest()
        ensemble.fit(self.X_train)
        
        predictions = ensemble.predict(self.X_test)
        
        # Should return {-1, 1}
        self.assertTrue(np.all(np.isin(predictions, [-1, 1])))
        
        # Should have some anomalies
        anomaly_count = np.sum(predictions == -1)
        self.assertGreater(anomaly_count, 0)
    
    def test_decision_function(self):
        """Test anomaly score computation."""
        ensemble = EnsembleIsolationForest()
        ensemble.fit(self.X_train)
        
        scores = ensemble.decision_function(self.X_test)
        
        # Scores should be continuous
        self.assertEqual(len(scores), len(self.X_test))
        self.assertTrue(np.all(np.isfinite(scores)))
    
    def test_decomposition(self):
        """Test explainable predictions."""
        ensemble = EnsembleIsolationForest()
        ensemble.fit(self.X_train, feature_names=self.feature_names)
        
        # Get decomposition for one sample
        result = ensemble.predict_with_decomposition(self.X_test[:1], self.feature_names)
        
        # Check structure
        self.assertIn('overall_score', result)
        self.assertIn('model_scores', result)
        self.assertIn('agreement', result)
        self.assertIn('top_features', result)
        
        # Check that all 3 models contributed
        self.assertEqual(len(result['model_scores']), 3)
    
    def test_update_weights(self):
        """Test adaptive weight adjustment."""
        ensemble = EnsembleIsolationForest()
        ensemble.fit(self.X_train)
        
        # Save original weights
        original_weights = ensemble.ensemble_weights.copy()
        
        # Update weights based on validation set
        # (Note: this requires y_val to have attack labels)
        ensemble.update_weights(self.X_test, self.y_test)
        
        # Weights should have changed
        new_weights = ensemble.ensemble_weights
        self.assertNotEqual(original_weights, new_weights)
    
    def test_save_load(self):
        """Test model persistence."""
        import tempfile
        import os
        
        ensemble = EnsembleIsolationForest()
        ensemble.fit(self.X_train)
        
        # Save
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pkl') as f:
            temp_path = f.name
        
        try:
            ensemble.save(temp_path)
            
            # Load
            loaded_ensemble = EnsembleIsolationForest.load(temp_path)
            
            # Check predictions match
            pred1 = ensemble.predict(self.X_test)
            pred2 = loaded_ensemble.predict(self.X_test)
            
            np.testing.assert_array_equal(pred1, pred2)
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)


class TestAdaptiveContamination(unittest.TestCase):
    """Test cases for Adaptive Contamination."""
    
    def test_initialization(self):
        """Test initialization."""
        adapter = AdaptiveContamination(base_contamination=0.1)
        
        self.assertEqual(adapter.contamination, 0.1)
        self.assertEqual(len(adapter.anomaly_history), 0)
    
    def test_update_low_rate(self):
        """Test adjustment when anomaly rate is too low."""
        adapter = AdaptiveContamination(
            base_contamination=0.1,
            adaptation_rate=0.01,
            window_size=1000
        )
        
        # Generate scores with low anomaly rate (2%)
        scores = np.random.uniform(0.1, 1.0, size=1000)  # All positive (normal)
        scores[:20] = np.random.uniform(-0.5, 0, size=20)  # 2% anomalies
        
        old_contamination = adapter.contamination
        adapter.update(scores)
        
        # Should decrease (be more sensitive)
        self.assertLess(adapter.contamination, old_contamination)
    
    def test_update_high_rate(self):
        """Test adjustment when anomaly rate is too high."""
        adapter = AdaptiveContamination(
            base_contamination=0.1,
            adaptation_rate=0.01,
            window_size=1000
        )
        
        # Generate scores with high anomaly rate (20%)
        scores = np.random.uniform(0.1, 1.0, size=800)  # 80% normal
        scores_anomaly = np.random.uniform(-1.0, 0, size=200)  # 20% anomalies
        all_scores = np.concatenate([scores, scores_anomaly])
        
        old_contamination = adapter.contamination
        adapter.update(all_scores)
        
        # Should increase (be less sensitive)
        self.assertGreater(adapter.contamination, old_contamination)
    
    def test_bounds(self):
        """Test contamination stays within bounds."""
        adapter = AdaptiveContamination(
            base_contamination=0.1,
            min_contamination=0.01,
            max_contamination=0.3
        )
        
        # Try to push below minimum
        low_scores = np.random.uniform(0.1, 1.0, size=1000)
        for _ in range(50):
            adapter.update(low_scores)
        
        self.assertGreaterEqual(adapter.contamination, 0.01)
        
        # Reset and try to push above maximum
        adapter.reset()
        high_scores = np.random.uniform(-1.0, 0, size=1000)
        for _ in range(50):
            adapter.update(high_scores)
        
        self.assertLessEqual(adapter.contamination, 0.3)
    
    def test_get_status(self):
        """Test status reporting."""
        adapter = AdaptiveContamination()
        
        status = adapter.get_status()
        
        self.assertIn('current_contamination', status)
        self.assertIn('recent_anomaly_rate', status)
        self.assertIn('is_stable', status)


if __name__ == '__main__':
    unittest.main()
