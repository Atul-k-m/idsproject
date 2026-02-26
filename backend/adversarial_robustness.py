"""
Phase 5: Adversarial Robustness Testing
========================================

Novel contribution: Adversarial attack generation and defense
for IDS robustness evaluation.

Research Innovation:
Attackers can craft adversarial examples to evade ML-based IDS.
We implement:
1. FGSM (Fast Gradient Sign Method) for adversarial examples
2. PGD (Projected Gradient Descent) for stronger attacks
3. Feature-constrained attacks (realistic network constraints)
4. Adversarial training for defense

This evaluates and improves IDS robustness.
"""

import numpy as np
from sklearn.metrics import accuracy_score


class AdversarialAttackGenerator:
    """
    Generate adversarial examples to test IDS robustness.
    
    Adversarial examples: Slightly modified inputs that fool the model.
    For IDS: Network flows modified to evade detection while
    remaining valid network traffic.
    """
    
    def __init__(self, model, feature_constraints=None):
        """
        Initialize adversarial attack generator.
        
        Args:
            model: Target model to attack
            feature_constraints: Dict of {feature_idx: (min, max)} for valid ranges
        """
        self.model = model
        self.feature_constraints = feature_constraints or {}
    
    def fgsm_attack(self, X, y, epsilon=0.1):
        """
        Fast Gradient Sign Method (FGSM) attack.
        
        Algorithm:
        1. Compute gradient of loss w.r.t. input
        2. Add epsilon * sign(gradient) to input
        3. Clip to valid feature ranges
        
        Args:
            X: Input samples
            y: True labels
            epsilon: Perturbation magnitude
            
        Returns:
            X_adv: Adversarial examples
        """
        print(f"[ADVERSARIAL] Generating FGSM attacks (epsilon={epsilon})...")
        
        # For sklearn models, approximate gradient using finite differences
        X_adv = X.copy()
        
        for i in range(len(X)):
            sample = X[i:i+1]
            
            # Compute gradient approximation
            gradient = np.zeros(sample.shape[1])
            
            for feat_idx in range(sample.shape[1]):
                # Finite difference
                delta = 1e-4
                sample_plus = sample.copy()
                sample_plus[0, feat_idx] += delta
                
                # Get predictions
                pred_orig = self.model.predict_proba(sample)[0]
                pred_plus = self.model.predict_proba(sample_plus)[0]
                
                # Gradient approximation
                gradient[feat_idx] = (pred_plus[y[i]] - pred_orig[y[i]]) / delta
            
            # FGSM perturbation
            perturbation = epsilon * np.sign(gradient)
            X_adv[i] = sample[0] + perturbation
            
            # Apply feature constraints
            X_adv[i] = self._apply_constraints(X_adv[i])
        
        # Evaluate attack success
        original_acc = accuracy_score(y, self.model.predict(X))
        adversarial_acc = accuracy_score(y, self.model.predict(X_adv))
        
        print(f"  Original accuracy: {original_acc*100:.2f}%")
        print(f"  Adversarial accuracy: {adversarial_acc*100:.2f}%")
        print(f"  Attack success rate: {(original_acc - adversarial_acc)*100:.2f}%")
        
        return X_adv
    
    def pgd_attack(self, X, y, epsilon=0.1, alpha=0.01, num_iter=10):
        """
        Projected Gradient Descent (PGD) attack.
        
        Stronger than FGSM - iterative multi-step attack.
        
        Args:
            X: Input samples
            y: True labels
            epsilon: Max perturbation (L-inf ball)
            alpha: Step size
            num_iter: Number of iterations
            
        Returns:
            X_adv: Adversarial examples
        """
        print(f"[ADVERSARIAL] Generating PGD attacks (eps={epsilon}, iters={num_iter})...")
        
        X_adv = X.copy()
        
        for iteration in range(num_iter):
            # Compute gradient (finite diff approximation)
            gradients = self._compute_gradients(X_adv, y)
            
            # Take step in gradient direction
            X_adv = X_adv + alpha * np.sign(gradients)
            
            # Project back to epsilon ball around original X
            perturbation = X_adv - X
            perturbation = np.clip(perturbation, -epsilon, epsilon)
            X_adv = X + perturbation
            
            # Apply feature constraints
            for i in range(len(X_adv)):
                X_adv[i] = self._apply_constraints(X_adv[i])
        
        # Evaluate
        original_acc = accuracy_score(y, self.model.predict(X))
        adversarial_acc = accuracy_score(y, self.model.predict(X_adv))
        
        print(f"  Attack success rate: {(original_acc - adversarial_acc)*100:.2f}%")
        
        return X_adv
    
    def feature_constrained_attack(self, X, y, epsilon=0.1, immutable_features=None):
        """
        Adversarial attack with network constraints.
        
        Some features can't be arbitrarily changed:
        - Packet size must be positive
        - IAT must be >= 0
        - Flag counts must be integers
        
        Args:
            X: Input samples
            y: True labels
            epsilon: Perturbation magnitude
            immutable_features: List of feature indices that can't be changed
            
        Returns:
            X_adv: Constrained adversarial examples
        """
        print("[ADVERSARIAL] Generating feature-constrained attacks...")
        
        immutable = set(immutable_features or [])
        X_adv = self.fgsm_attack(X, y, epsilon)
        
        # Reset immutable features
        for i in range(len(X_adv)):
            for feat_idx in immutable:
                X_adv[i, feat_idx] = X[i, feat_idx]
        
        # Ensure network validity
        X_adv = np.maximum(X_adv, 0)  # All features non-negative
        
        return X_adv
    
    def _compute_gradients(self, X, y):
        """Compute gradient approximation using finite differences."""
        gradients = np.zeros_like(X)
        
        for i in range(len(X)):
            for feat_idx in range(X.shape[1]):
                delta = 1e-4
                X_plus = X.copy()
                X_plus[i, feat_idx] += delta
                
                pred_orig = self.model.predict_proba(X[i:i+1])[0]
                pred_plus = self.model.predict_proba(X_plus[i:i+1])[0]
                
                gradients[i, feat_idx] = (pred_plus[y[i]] - pred_orig[y[i]]) / delta
        
        return gradients
    
    def _apply_constraints(self, sample):
        """Apply feature value constraints."""
        # Non-negative features (network traffic can't be negative)
        sample = np.maximum(sample, 0)
        
        # Apply custom constraints
        for feat_idx, (min_val, max_val) in self.feature_constraints.items():
            sample[feat_idx] = np.clip(sample[feat_idx], min_val, max_val)
        
        return sample
    
    def evaluate_robustness(self, X_test, y_test, epsilons=[0.01, 0.05, 0.1, 0.2]):
        """
        Comprehensive robustness evaluation across multiple epsilon values.
        
        Returns robustness curve data for plotting.
        """
        print("\n[ADVERSARIAL] Evaluating model robustness...")
        print("="*60)
        
        results = []
        
        for eps in epsilons:
            X_adv = self.fgsm_attack(X_test, y_test, epsilon=eps)
            
            acc_clean = accuracy_score(y_test, self.model.predict(X_test))
            acc_adv = accuracy_score(y_test, self.model.predict(X_adv))
            
            results.append({
                'epsilon': eps,
                'clean_accuracy': acc_clean,
                'adversarial_accuracy': acc_adv,
                'robustness': acc_adv / acc_clean if acc_clean > 0 else 0
            })
            
            print(f"  Epsilon {eps}: {acc_adv*100:.2f}% accuracy (robustness: {(acc_adv/acc_clean)*100:.1f}%)")
        
        print("="*60)
        return results


class AdversarialDefense:
    """
    Adversarial training for robust IDS.
    
    Defense strategy: Train on mixture of clean and adversarial examples.
    """
    
    def __init__(self, base_model):
        """
        Initialize adversarial defense.
        
        Args:
            base_model: Model to defend (must support fit())
        """
        self.base_model = base_model
        self.attack_generator = None
    
    def adversarial_training(self, X_train, y_train, epsilon=0.1, adversarial_ratio=0.5):
        """
        Train model on mixture of clean and adversarial examples.
        
        Args:
            X_train: Training features
            y_train: Training labels
            epsilon: Adversarial perturbation strength
            adversarial_ratio: Fraction of adversarial examples (0.5 = 50/50 mix)
            
        Returns:
            Robust model
        """
        print("\n[DEFENSE] Starting adversarial training...")
        print(f"  Epsilon: {epsilon}")
        print(f"  Adversarial ratio: {adversarial_ratio*100:.0f}%")
        
        # First, train base model
        self.base_model.fit(X_train, y_train)
        
        # Generate adversarial examples
        self.attack_generator = AdversarialAttackGenerator(self.base_model)
        X_adv = self.attack_generator.fgsm_attack(X_train, y_train, epsilon)
        
        # Create mixed dataset
        n_adv = int(len(X_train) * adversarial_ratio)
        indices_adv = np.random.choice(len(X_train), n_adv, replace=False)
        indices_clean = np.random.choice(len(X_train), len(X_train) - n_adv, replace=False)
        
        X_mixed = np.vstack([X_train[indices_clean], X_adv[indices_adv]])
        y_mixed = np.hstack([y_train[indices_clean], y_train[indices_adv]])
        
        # Retrain on mixed dataset
        print(f"  Retraining on {len(X_mixed)} samples ({n_adv} adversarial)...")
        self.base_model.fit(X_mixed, y_mixed)
        
        print("[DEFENSE] Adversarial training complete!")
        return self.base_model
    
    def ensemble_defense(self, models, X):
        """
        Ensemble voting for robustness.
        
        Adversarial examples often fool individual models but not ensembles.
        """
        predictions = []
        
        for model in models:
            pred = model.predict(X)
            predictions.append(pred)
        
        # Majority vote
        predictions = np.array(predictions)
        ensemble_pred = np.apply_along_axis(
            lambda x: np.bincount(x).argmax(),
            axis=0,
            arr=predictions
        )
        
        return ensemble_pred


class RobustnessEvaluator:
    """
    Comprehensive robustness evaluation suite.
    
    Tests model against various attacks and reports metrics.
    """
    
    def __init__(self, model):
        """
        Initialize evaluator.
        
        Args:
            model: Model to evaluate
        """
        self.model = model
        self.attack_gen = AdversarialAttackGenerator(model)
    
    def full_evaluation(self, X_test, y_test):
        """
        Run complete robustness evaluation.
        
        Returns comprehensive report.
        """
        print("\n" + "="*60)
        print("ADVERSARIAL ROBUSTNESS EVALUATION")
        print("="*60)
        
        report = {}
        
        # 1. FGSM attacks
        print("\n1. FGSM Attack Evaluation")
        fgsm_results = self.attack_gen.evaluate_robustness(
            X_test, y_test,
            epsilons=[0.01, 0.05, 0.1, 0.2]
        )
        report['fgsm'] = fgsm_results
        
        # 2. PGD attacks (stronger)
        print("\n2. PGD Attack Evaluation")
        X_pgd = self.attack_gen.pgd_attack(X_test, y_test, epsilon=0.1, num_iter=10)
        pgd_acc = accuracy_score(y_test, self.model.predict(X_pgd))
        report['pgd'] = {'accuracy': pgd_acc}
        
        # 3. Feature-constrained attacks
        print("\n3. Feature-Constrained Attack Evaluation")
        X_constrained = self.attack_gen.feature_constrained_attack(
            X_test, y_test, epsilon=0.1
        )
        constrained_acc = accuracy_score(y_test, self.model.predict(X_constrained))
        report['constrained'] = {'accuracy': constrained_acc}
        
        print("\n" + "="*60)
        print("EVALUATION COMPLETE")
        print("="*60)
        
        return report


# Convenience functions
def test_adversarial_robustness(model, X_test, y_test):
    """Quick robustness test for Phase 5."""
    evaluator = RobustnessEvaluator(model)
    return evaluator.full_evaluation(X_test, y_test)


def train_robust_model(model, X_train, y_train, epsilon=0.1):
    """Train model with adversarial defense."""
    defense = AdversarialDefense(model)
    return defense.adversarial_training(X_train, y_train, epsilon)
