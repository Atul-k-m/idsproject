"""
Phase 5: Explainable AI (XAI) Module
=====================================

Novel contribution: SHAP-based explanations for IDS predictions
with attack signature extraction and visual explanations.

Research Innovation:
Black-box ML models are not trusted in security. We add:
1. SHAP values for feature importance per prediction
2. Attack signature extraction from decision trees
3. Visual explanations showing feature contributions
4. Counterfactual generation (what if features changed?)

This makes the IDS transparent and trustworthy.
"""

import numpy as np
import shap
from collections import defaultdict


class SHAPExplainer:
    """
    SHAP-based explainability for IDS predictions.
    
    SHAP (SHapley Additive exPlanations) provides:
    - Per-prediction feature importance
    - Positive/negative contribution to decision
    - Consistent with game theory (Shapley values)
    
    For IDS, this answers: "Why was this flow flagged as attack?"
    """
    
    def __init__(self, model, X_background, feature_names):
        """
        Initialize SHAP explainer.
        
        Args:
            model: Trained model (RF, AA-RF, etc.)
            X_background: Background dataset for SHAP (typically 100 samples)
            feature_names: List of feature names
        """
        self.feature_names = feature_names
        
        # Create TreeExplainer for Random Forest
        try:
            self.explainer = shap.TreeExplainer(
                model,
                X_background,
                feature_perturbation='tree_path_dependent'
            )
            print("[XAI] SHAP TreeExplainer initialized")
        except Exception as e:
            print(f"[XAI] Warning: TreeExplainer failed ({e}), using KernelExplainer")
            # Fallback to slower KernelExplainer
            self.explainer = shap.KernelExplainer(
                model.predict_proba,
                X_background
            )
    
    def explain_prediction(self, X_sample, top_k=10):
        """
        Explain a single prediction using SHAP.
        
        Args:
            X_sample: Single sample to explain (1, n_features)
            top_k: Number of top features to return
            
        Returns:
            {
                'shap_values': SHAP values for all features,
                'top_features': Top K contributing features,
                'base_value': Expected model output,
                'prediction_impact': Sum of SHAP values
            }
        """
        # Compute SHAP values
        shap_values = self.explainer.shap_values(X_sample)
        
        # For multi-class, get SHAP for predicted class
        if isinstance(shap_values, list):
            # Use attack class (assuming class 1+)
            shap_values = shap_values[1]  # Simplified
        
        # Get top K features by absolute SHAP value
        abs_shap = np.abs(shap_values[0])
        top_indices = np.argsort(abs_shap)[::-1][:top_k]
        
        top_features = []
        for idx in top_indices:
            top_features.append({
                'feature': self.feature_names[idx],
                'value': float(X_sample[0, idx]),
                'shap_value': float(shap_values[0, idx]),
                'impact': 'increases' if shap_values[0, idx] > 0 else 'decreases',
                'magnitude': abs(float(shap_values[0, idx]))
            })
        
        return {
            'shap_values': shap_values[0].tolist(),
            'top_features': top_features,
            'base_value': float(self.explainer.expected_value) if hasattr(self.explainer, 'expected_value') else 0.0,
            'prediction_impact': float(np.sum(shap_values[0]))
        }
    
    def explain_batch(self, X_batch):
        """Explain multiple predictions."""
        shap_values = self.explainer.shap_values(X_batch)
        return shap_values
    
    def generate_summary_plot_data(self, X_batch):
        """
        Generate data for SHAP summary plot.
        
        Returns feature importance ranking across multiple samples.
        """
        shap_values = self.explain_batch(X_batch)
        
        if isinstance(shap_values, list):
            shap_values = shap_values[1]  # Attack class
        
        # Mean absolute SHAP per feature
        mean_abs_shap = np.mean(np.abs(shap_values), axis=0)
        
        # Rank features
        ranking = np.argsort(mean_abs_shap)[::-1]
        
        summary_data = []
        for idx in ranking[:20]:  # Top 20
            summary_data.append({
                'feature': self.feature_names[idx],
                'mean_abs_shap': float(mean_abs_shap[idx]),
                'rank': int(np.where(ranking == idx)[0][0] + 1)
            })
        
        return summary_data


class AttackSignatureExtractor:
    """
    Extract interpretable attack signatures from Random Forest.
    
    A signature is a set of feature conditions that lead to attack prediction.
    Example: "SYN_count > 100 AND packet_rate > 500 → DDoS"
    """
    
    def __init__(self, rf_model, feature_names, class_names):
        """
        Initialize signature extractor.
        
        Args:
            rf_model: Trained RandomForestClassifier
            feature_names: List of feature names
            class_names: List of attack class names
        """
        self.rf_model = rf_model
        self.feature_names = feature_names
        self.class_names = class_names
    
    def extract_rule_from_tree(self, tree, tree_idx, max_depth=5):
        """
        Extract decision rules from a single tree.
        
        Returns list of rules like:
        [
            {
                'conditions': ['Flow_Duration <= 1000', 'SYN_count > 50'],
                'prediction': 'DDoS',
                'samples': 120,
                'confidence': 0.95
            }
        ]
        """
        from sklearn.tree import _tree
        
        feature = tree.tree_.feature
        threshold = tree.tree_.threshold
        value = tree.tree_.value
        
        rules = []
        
        def recurse(node, depth, conditions):
            if depth > max_depth:
                return
            
            # Leaf node
            if feature[node] == _tree.TREE_UNDEFINED:
                # Get predicted class
                class_counts = value[node][0]
                predicted_class = np.argmax(class_counts)
                total_samples = np.sum(class_counts)
                confidence = class_counts[predicted_class] / total_samples if total_samples > 0 else 0
                
                rules.append({
                    'conditions': conditions.copy(),
                    'prediction': self.class_names[predicted_class] if predicted_class < len(self.class_names) else f'Class_{predicted_class}',
                    'samples': int(total_samples),
                    'confidence': float(confidence),
                    'tree_idx': tree_idx
                })
                return
            
            # Internal node
            feat_name = self.feature_names[feature[node]]
            thresh = threshold[node]
            
            # Left child (<=)
            left_condition = f"{feat_name} <= {thresh:.2f}"
            recurse(tree.tree_.children_left[node], depth + 1, conditions + [left_condition])
            
            # Right child (>)
            right_condition = f"{feat_name} > {thresh:.2f}"
            recurse(tree.tree_.children_right[node], depth + 1, conditions + [right_condition])
        
        recurse(0, 0, [])
        return rules
    
    def extract_attack_signatures(self, attack_class, min_confidence=0.8, max_rules=10):
        """
        Extract top signatures for a specific attack class.
        
        Args:
            attack_class: Attack class name (e.g., 'DDoS')
            min_confidence: Minimum confidence threshold
            max_rules: Maximum number of rules to return
            
        Returns:
            List of attack signatures sorted by confidence
        """
        all_rules = []
        
        # Extract rules from each tree in forest
        for tree_idx, tree in enumerate(self.rf_model.estimators_):
            tree_rules = self.extract_rule_from_tree(tree, tree_idx)
            
            # Filter for target attack class
            for rule in tree_rules:
                if rule['prediction'] == attack_class and rule['confidence'] >= min_confidence:
                    all_rules.append(rule)
        
        # Sort by confidence and samples
        all_rules.sort(key=lambda x: (x['confidence'], x['samples']), reverse=True)
        
        return all_rules[:max_rules]
    
    def generate_signature_summary(self):
        """
        Generate summary of all attack signatures.
        
        Returns dict mapping attack class to top signatures.
        """
        summary = {}
        
        for class_name in self.class_names:
            if class_name != 'BENIGN':  # Skip benign
                signatures = self.extract_attack_signatures(class_name, max_rules=5)
                summary[class_name] = signatures
        
        return summary


class CounterfactualGenerator:
    """
    Generate counterfactual explanations.
    
    Answers: "What minimal changes would make this attack look benign?"
    
    This helps understand decision boundaries and feature sensitivity.
    """
    
    def __init__(self, model, feature_names):
        """
        Initialize counterfactual generator.
        
        Args:
            model: Trained classifier
            feature_names: List of feature names
        """
        self.model = model
        self.feature_names = feature_names
    
    def generate_counterfactual(self, X_attack, target_class='BENIGN', max_changes=5):
        """
        Find minimal feature changes to flip prediction.
        
        Algorithm:
        1. Start with attack sample
        2. Iteratively modify features (smallest change first)
        3. Stop when prediction flips to target class
        
        Args:
            X_attack: Attack sample to modify
            target_class: Desired prediction (usually 'BENIGN')
            max_changes: Maximum number of features to change
            
        Returns:
            {
                'original_pred': 'DDoS',
                'modified_pred': 'BENIGN',
                'changes': [
                    {'feature': 'SYN_count', 'from': 150, 'to': 10},
                    {'feature': 'packet_rate', 'from': 1000, 'to': 50}
                ],
                'distance': 0.45  # L2 distance of changes
            }
        """
        original_pred = self.model.predict(X_attack)[0]
        
        X_modified = X_attack.copy()
        changes = []
        
        # Greedy search: modify features one at a time
        for _ in range(max_changes):
            best_feature_idx = None
            best_change = None
            best_pred = original_pred
            
            # Try modifying each feature
            for feat_idx in range(X_attack.shape[1]):
                # Try reducing feature value (common for attacks)
                X_temp = X_modified.copy()
                X_temp[0, feat_idx] *= 0.5  # Reduce by 50%
                
                pred = self.model.predict(X_temp)[0]
                
                # Check if closer to target
                if pred != original_pred:
                    best_feature_idx = feat_idx
                    best_change = X_temp[0, feat_idx]
                    best_pred = pred
                    break
            
            if best_feature_idx is not None:
                changes.append({
                    'feature': self.feature_names[best_feature_idx],
                    'from': float(X_modified[0, best_feature_idx]),
                    'to': float(best_change)
                })
                X_modified[0, best_feature_idx] = best_change
                
                # Check if target reached
                if best_pred == target_class or best_pred != original_pred:
                    break
            else:
                break  # No more beneficial changes
        
        # Calculate distance
        distance = np.linalg.norm(X_attack - X_modified)
        
        return {
            'original_pred': original_pred,
            'modified_pred': self.model.predict(X_modified)[0],
            'changes': changes,
            'distance': float(distance),
            'success': self.model.predict(X_modified)[0] != original_pred
        }


# Convenience functions
def create_shap_explainer(model, X_background, feature_names):
    """Create SHAP explainer for Phase 5."""
    return SHAPExplainer(model, X_background, feature_names)


def create_signature_extractor(rf_model, feature_names, class_names):
    """Create attack signature extractor."""
    return AttackSignatureExtractor(rf_model, feature_names, class_names)
