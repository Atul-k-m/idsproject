"""
Adaptive Contamination Parameter Adjustment
============================================

Novel contribution: Dynamic contamination adjustment based on real-time
traffic patterns and anomaly detection trends.

Research Innovation:
Traditional Isolation Forest uses a fixed contamination parameter.
We adapt it dynamically based on:
1. Recent anomaly detection rate (rolling window)
2. Traffic pattern shifts (distribution changes)
3. Time-of-day patterns (business hours vs off-hours)

This makes the system self-tuning and robust to concept drift.
"""

import numpy as np
from collections import deque
from datetime import datetime
import json


class AdaptiveContamination:
    """
    Dynamically adjust Isolation Forest contamination parameter.
    
    Algorithm:
    - Monitor recent anomaly detection rate
    - If rate too low (< 5%): decrease contamination (more sensitive)
    - If rate too high (> 15%): increase contamination (less sensitive)
    - Smooth adjustments to avoid oscillation
    
    Benefits:
    - Adapts to changing traffic patterns
    - Self-tuning system
    - Reduces manual parameter tuning
    - Handles concept drift
    """
    
    def __init__(self, base_contamination=0.1, adaptation_rate=0.01, 
                 window_size=1000, min_contamination=0.01, max_contamination=0.3):
        """
        Initialize adaptive contamination controller.
        
        Args:
            base_contamination: Initial contamination value
            adaptation_rate: How fast to adapt (0.01 = 1% per update)
            window_size: Number of recent samples to track
            min_contamination: Lower bound (too low = too many false positives)
            max_contamination: Upper bound (too high = miss real attacks)
        """
        self.contamination = base_contamination
        self.adaptation_rate = adaptation_rate
        self.window_size = window_size
        self.min_contamination = min_contamination
        self.max_contamination = max_contamination
        
        # Rolling window of anomaly scores
        self.anomaly_history = deque(maxlen=window_size)
        
        # Track contamination changes over time
        self.contamination_history = []
        
        # Target anomaly rate bounds
        self.target_min_rate = 0.05  # 5% minimum
        self.target_max_rate = 0.15  # 15% maximum
        
        # Time-of-day awareness
        self.hourly_baselines = {}  # hour -> expected_contamination
        
    def update(self, new_scores, timestamp=None):
        """
        Update contamination based on recent anomaly scores.
        
        Args:
            new_scores: Array of decision_function scores from IF
            timestamp: Optional datetime for time-aware adjustment
            
        Returns:
            Updated contamination value
        """
        # Add new scores to history
        for score in new_scores:
            self.anomaly_history.append(score)
        
        # Need minimum samples before adapting
        if len(self.anomaly_history) < 100:
            return self.contamination
        
        # Calculate recent anomaly rate
        recent_scores = list(self.anomaly_history)
        anomaly_rate = np.mean(np.array(recent_scores) < 0)
        
        # Adjust contamination based on rate
        old_contamination = self.contamination
        
        if anomaly_rate < self.target_min_rate:
            # Too few anomalies detected - be more sensitive
            self.contamination = max(
                self.min_contamination, 
                self.contamination - self.adaptation_rate
            )
            reason = "Low anomaly rate - increasing sensitivity"
            
        elif anomaly_rate > self.target_max_rate:
            # Too many anomalies - be less sensitive (reduce false positives)
            self.contamination = min(
                self.max_contamination, 
                self.contamination + self.adaptation_rate
            )
            reason = "High anomaly rate - reducing sensitivity"
            
        else:
            # In target range - no adjustment needed
            reason = "Anomaly rate in target range"
        
        # Record change
        if timestamp is None:
            timestamp = datetime.now()
        
        self.contamination_history.append({
            'timestamp': timestamp.isoformat(),
            'contamination': self.contamination,
            'anomaly_rate': anomaly_rate,
            'reason': reason
        })
        
        # Log significant changes
        if abs(old_contamination - self.contamination) > 0.001:
            print(f"[ADAPTIVE-CONTAM] {reason}")
            print(f"  Anomaly rate: {anomaly_rate*100:.2f}%")
            print(f"  Contamination: {old_contamination:.4f} → {self.contamination:.4f}")
        
        return self.contamination
    
    def get_hourly_baseline(self, hour):
        """
        Get expected contamination for a specific hour.
        
        Business hours (9-17) typically have lower anomaly rates.
        Off-hours might have more suspicious activity.
        """
        if hour in self.hourly_baselines:
            return self.hourly_baselines[hour]
        
        # Default patterns
        if 9 <= hour <= 17:
            # Business hours - expect more normal traffic
            return max(self.base_contamination - 0.02, self.min_contamination)
        else:
            # Off-hours - be more suspicious
            return min(self.base_contamination + 0.02, self.max_contamination)
    
    def learn_hourly_patterns(self, historical_data):
        """
        Learn hour-specific contamination from historical data.
        
        Args:
            historical_data: List of (timestamp, anomaly_score) tuples
        """
        hourly_scores = {h: [] for h in range(24)}
        
        for timestamp, score in historical_data:
            hour = timestamp.hour
            hourly_scores[hour].append(score)
        
        # Calculate optimal contamination per hour
        for hour, scores in hourly_scores.items():
            if len(scores) > 0:
                anomaly_rate = np.mean(np.array(scores) < 0)
                self.hourly_baselines[hour] = min(
                    max(anomaly_rate, self.min_contamination),
                    self.max_contamination
                )
        
        print(f"[ADAPTIVE-CONTAM] Learned hourly baselines:")
        for hour in sorted(self.hourly_baselines.keys()):
            print(f"  Hour {hour:02d}: contamination={self.hourly_baselines[hour]:.4f}")
    
    def apply_time_aware_adjustment(self, timestamp=None):
        """
        Adjust contamination based on current time of day.
        """
        if timestamp is None:
            timestamp = datetime.now()
        
        hour = timestamp.hour
        baseline = self.get_hourly_baseline(hour)
        
        # Smoothly move towards hourly baseline
        alpha = 0.1  # Smoothing factor
        self.contamination = alpha * baseline + (1 - alpha) * self.contamination
        
        # Ensure bounds
        self.contamination = max(self.min_contamination, 
                                 min(self.max_contamination, self.contamination))
    
    def get_status(self):
        """
        Get current status for monitoring/debugging.
        
        Returns:
            Dict with current state
        """
        recent_scores = list(self.anomaly_history) if len(self.anomaly_history) > 0 else []
        
        return {
            'current_contamination': self.contamination,
            'samples_tracked': len(self.anomaly_history),
            'recent_anomaly_rate': np.mean(np.array(recent_scores) < 0) if len(recent_scores) > 0 else 0,
            'target_range': f"{self.target_min_rate*100:.1f}%-{self.target_max_rate*100:.1f}%",
            'adjustments_made': len(self.contamination_history),
            'is_stable': len(self.contamination_history) > 0 and 
                         self.contamination_history[-1]['reason'] == "Anomaly rate in target range"
        }
    
    def reset(self):
        """Reset to initial state."""
        self.contamination = self.base_contamination
        self.anomaly_history.clear()
        self.contamination_history.clear()
    
    def save_history(self, filepath):
        """Save contamination adjustment history to JSON."""
        with open(filepath, 'w') as f:
            json.dump({
                'current_contamination': self.contamination,
                'history': self.contamination_history,
                'hourly_baselines': self.hourly_baselines
            }, f, indent=2)
    
    @staticmethod
    def load_history(filepath):
        """Load contamination history from JSON."""
        adapter = AdaptiveContamination()
        
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        adapter.contamination = data['current_contamination']
        adapter.contamination_history = data['history']
        adapter.hourly_baselines = data.get('hourly_baselines', {})
        
        return adapter


# Convenience functions for integration
def create_adaptive_contamination(base_contamination=0.1):
    """Create adaptive contamination controller for a model."""
    return AdaptiveContamination(
        base_contamination=base_contamination,
        adaptation_rate=0.01,
        window_size=1000
    )


def update_contamination_from_inference(adapter, model, X_recent):
    """
    Update contamination after recent inferences.
    
    Args:
        adapter: AdaptiveContamination instance
        model: Isolation Forest model
        X_recent: Recent samples (for computing new scores)
        
    Returns:
        Updated contamination value
    """
    scores = model.decision_function(X_recent)
    new_contamination = adapter.update(scores)
    
    # Update the model's contamination parameter
    # Note: sklearn IF doesn't support dynamic contamination easily,
    # so this is more for tracking/logging. In production, retrain periodically.
    
    return new_contamination
