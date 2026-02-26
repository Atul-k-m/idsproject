"""
Unit Tests for AA-RF Model
===========================

Tests for the novel Adaptive Anomaly-Guided Random Forest algorithm.
"""

import pytest
import numpy as np
from sklearn.datasets import make_classification
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.model_selection import train_test_split

import sys
import os
sys.path.append(os.path.dirname(__file__))

from aa_rf_model import (
    FeatureSpacePartitioner,
    LearnedWeightingFunction,
    AdaptiveAnomalyGuidedRF
)


class TestFeatureSpacePartitioner:
    """Test feature space partitioning logic."""
    
    def test_partition_normal_region(self):
        partitioner = FeatureSpacePartitioner(threshold_high=0.05, threshold_low=-0.15)
        iso_scores = np.array([0.2, 0.1, 0.06])  # All above threshold_high
        regions = partitioner.partition(iso_scores)
        assert np.all(regions == 2), "High scores should be classified as Normal (2)"
    
    def test_partition_anomalous_region(self):
        partitioner = FeatureSpacePartitioner(threshold_high=0.05, threshold_low=-0.15)
        iso_scores = np.array([-0.3, -0.2, -0.16])  # All below threshold_low
        regions = partitioner.partition(iso_scores)
        assert np.all(regions == 0), "Low scores should be classified as Anomalous (0)"
    
    def test_partition_borderline_region(self):
        partitioner = FeatureSpacePartitioner(threshold_high=0.05, threshold_low=-0.15)
        iso_scores = np.array([0.04, 0.0, -0.1])  # Between thresholds
        regions = partitioner.partition(iso_scores)
        assert np.all(regions == 1), "Mid scores should be classified as Borderline (1)"
    
    def test_partition_mixed_regions(self):
        partitioner = FeatureSpacePartitioner()
        iso_scores = np.array([0.2, 0.0, -0.3])  # Normal, Borderline, Anomalous
        regions = partitioner.partition(iso_scores)
        expected = np.array([2, 1, 0])
        assert np.array_equal(regions, expected), "Mixed scores should partition correctly"


class TestLearnedWeightingFunction:
    """Test learned weighting function."""
    
    def test_heuristic_fallback_high_confidence(self):
        weighting_fn = LearnedWeightingFunction()
        iso_score = 0.0
        rf_probs = np.array([0.05, 0.92, 0.03])  # High confidence
        
        alpha = weighting_fn.predict_weight(iso_score, rf_probs)
        assert alpha > 0.9, "High RF confidence should result in high alpha"
    
    def test_heuristic_fallback_low_confidence(self):
        weighting_fn = LearnedWeightingFunction()
        iso_score = -0.2
        rf_probs = np.array([0.3, 0.35, 0.35])  # Low confidence
        
        alpha = weighting_fn.predict_weight(iso_score, rf_probs)
        assert alpha < 0.5, "Low RF confidence should result in low alpha"
    
    def test_weight_bounds(self):
        """Test that alpha is always in [0, 1]."""
        weighting_fn = LearnedWeightingFunction()
        
        test_cases = [
            (0.5, np.array([0.5, 0.5])),
            (-0.5, np.array([0.1, 0.9])),
            (0.3, np.array([0.7, 0.3]))
        ]
        
        for iso_score, rf_probs in test_cases:
            alpha = weighting_fn.predict_weight(iso_score, rf_probs)
            assert 0.0 <= alpha <= 1.0, f"Alpha {alpha} out of bounds for iso={iso_score}"


class TestAdaptiveAnomalyGuidedRF:
    """Test complete AA-RF model."""
    
    @pytest.fixture
    def synthetic_data(self):
        """Create synthetic dataset for testing."""
        X, y = make_classification(
            n_samples=1000,
            n_features=78,
            n_informative=50,
            n_redundant=10,
            n_classes=5,
            random_state=42
        )
        
        # Split and scale
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.3, random_state=42
        )
        
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        
        le = LabelEncoder()
        y_train_encoded = le.fit_transform(y_train)
        y_test_encoded = le.transform(y_test)
        
        return {
            'X_train': X_train_scaled,
            'X_test': X_test_scaled,
            'y_train': y_train_encoded,
            'y_test': y_test_encoded,
            'scaler': scaler,
            'label_encoder': le
        }
    
    def test_model_fit(self, synthetic_data):
        """Test that model trains without errors."""
        model = AdaptiveAnomalyGuidedRF()
        
        model.fit(
            synthetic_data['X_train'],
            synthetic_data['y_train'],
            synthetic_data['label_encoder'],
            synthetic_data['scaler']
        )
        
        assert model.iso_forest is not None
        assert model.rf_normal is not None
        assert model.rf_borderline is not None
        assert model.rf_anomalous is not None
    
    def test_model_predict(self, synthetic_data):
        """Test prediction on single sample."""
        model = AdaptiveAnomalyGuidedRF()
        model.fit(
            synthetic_data['X_train'],
            synthetic_data['y_train'],
            synthetic_data['label_encoder'],
            synthetic_data['scaler']
        )
        
        sample = synthetic_data['X_test'][0]
        prediction = model.predict(np.array([sample]))[0]
        
        assert isinstance(prediction, (int, np.integer))
        assert 0 <= prediction < len(synthetic_data['label_encoder'].classes_)
    
    def test_model_predict_proba(self, synthetic_data):
        """Test probability prediction."""
        model = AdaptiveAnomalyGuidedRF()
        model.fit(
            synthetic_data['X_train'],
            synthetic_data['y_train'],
            synthetic_data['label_encoder'],
            synthetic_data['scaler']
        )
        
        sample = synthetic_data['X_test'][0]
        proba = model.predict_proba(sample)[0]
        
        assert len(proba) == len(synthetic_data['label_encoder'].classes_)
        assert np.isclose(np.sum(proba), 1.0), "Probabilities should sum to 1"
        assert np.all(proba >= 0) and np.all(proba <= 1), "Probs should be in [0,1]"
    
    def test_detailed_decision_function(self, synthetic_data):
        """Test detailed decision output."""
        model = AdaptiveAnomalyGuidedRF()
        model.fit(
            synthetic_data['X_train'],
            synthetic_data['y_train'],
            synthetic_data['label_encoder'],
            synthetic_data['scaler']
        )
        
        sample = synthetic_data['X_test'][0]
        details = model.decision_function_detailed(sample)
        
        assert 'iso_score' in details
        assert 'region' in details
        assert 'region_name' in details
        assert 'model_used' in details
        assert 'rf_probs' in details
        assert 'alpha' in details
        assert 'final_probs' in details
        
        assert details['region'] in [0, 1, 2]
        assert 0.0 <= details['alpha'] <= 1.0
    
    def test_model_save_load(self, synthetic_data, tmp_path):
        """Test model persistence."""
        model = AdaptiveAnomalyGuidedRF()
        model.fit(
            synthetic_data['X_train'],
            synthetic_data['y_train'],
            synthetic_data['label_encoder'],
            synthetic_data['scaler']
        )
        
        # Save
        model_path = tmp_path / "test_aa_rf.pkl"
        model.save(str(model_path))
        
        # Load
        loaded_model = AdaptiveAnomalyGuidedRF.load(str(model_path))
        
        # Test predictions match
        sample = synthetic_data['X_test'][0]
        orig_pred = model.predict(np.array([sample]))[0]
        loaded_pred = loaded_model.predict(np.array([sample]))[0]
        
        assert orig_pred == loaded_pred, "Loaded model should produce same predictions"


def test_integration_with_model_engine():
    """Test that AA-RF can be integrated with existing pipeline."""
    from aa_rf_integration import train_aa_rf, predict_aa_rf
    
    # Create minimal synthetic data
    X, y = make_classification(n_samples=200, n_features=78, n_classes=3, random_state=42)
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    le = LabelEncoder()
    y_encoded = le.fit_transform(y)
    
    # Train AA-RF
    model = train_aa_rf(X_scaled, y_encoded, le, scaler)
    
    # Predict
    result = predict_aa_rf(model, X_scaled[0], le)
    
    # Verify output format
    assert 'prediction' in result
    assert 'confidence' in result
    assert 'risk_level' in result
    assert 'risk_score' in result
    assert 'method' in result
    assert 'AA-RF' in result['method']


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
