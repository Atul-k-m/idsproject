"""
Generate samples for ALL attack types including synthetic data for those not in CIC-IDS2017.
Maps all frontend attack IDs to proper CIC-IDS classes or creates synthetic attack vectors.
"""
import numpy as np
import joblib
import os

MODEL_DIR = 'd:/idsm/backend/models'

def main():
    # Load existing scaler
    scaler_path = os.path.join(MODEL_DIR, 'scaler.pkl')
    if os.path.exists(scaler_path):
        scaler = joblib.load(scaler_path)
        n_features = scaler.n_features_in_
        print(f"Loaded scaler with {n_features} features")
    else:
        n_features = 78
        print(f"No scaler found, using {n_features} features")
    
    # Load existing samples to get base patterns
    samples_path = os.path.join(MODEL_DIR, 'samples.pkl')
    existing = {}
    if os.path.exists(samples_path):
        existing = joblib.load(samples_path)
        print(f"Loaded {len(existing)} existing samples")
    
    # Define ALL attack categories and their mappings
    # For attacks not in CIC-IDS, we create synthetic vectors based on similar attack patterns
    
    ATTACK_SAMPLES = {}
    
    # === CIC-IDS2017 Classes (Real Data) ===
    # These should already exist in the dataset
    CIC_CLASSES = ['BENIGN', 'DDoS', 'DoS slowloris', 'PortScan', 'FTP-Patator']
    
    # Copy existing real samples
    for cls in existing:
        ATTACK_SAMPLES[cls] = existing[cls]
        print(f"  Copied real sample: {cls}")
    
    # === Synthetic Attack Vectors ===
    # Create attack patterns based on network behavior characteristics
    # High values in certain features indicate attack patterns
    
    def create_attack_vector(base_pattern, attack_intensity=0.8):
        """Create a synthetic attack vector with specific characteristics."""
        vector = np.zeros(n_features)
        
        # Apply base pattern (scaled values indicating attack)
        for idx, val in base_pattern.items():
            if idx < n_features:
                vector[idx] = val * attack_intensity
        
        # Add some randomness
        vector += np.random.uniform(-0.1, 0.1, n_features)
        return vector.tolist()
    
    # Attack patterns based on network flow characteristics
    # Features: Flow Duration, Fwd Packets, Bwd Packets, Packet Length, Flow Bytes/s, etc.
    
    DOS_PATTERN = {
        0: 2.5,   # High flow duration (scaled)
        1: 3.0,   # High forward packets
        2: 0.5,   # Low backward packets (one-way flood)
        4: 2.8,   # Large packet length
        5: 3.5,   # High flow bytes/s
        10: 2.5,  # High packet rate
        15: 3.0,  # High IAT variance
    }
    
    WEB_ATTACK_PATTERN = {
        0: 1.5,   # Medium flow duration
        1: 1.8,   # Multiple forward packets
        2: 2.0,   # Multiple backward packets (responses)
        3: 2.5,   # Variable packet sizes
        6: 2.0,   # Moderate bytes rate
        20: 2.5,  # High subflow fwd packets
    }
    
    BRUTE_FORCE_PATTERN = {
        0: 1.2,   # Short flows (many attempts)
        1: 2.0,   # Many forward packets
        2: 1.5,   # Some responses
        10: 3.0,  # High packet rate (rapid attempts)
        25: 2.5,  # High active time
    }
    
    PORTSCAN_PATTERN = {
        0: 0.8,   # Short flows
        1: 1.2,   # Single probe packets
        2: 0.5,   # Few responses
        10: 3.5,  # Very high rate (scanning)
        30: 2.0,  # Many destinations
    }
    
    BOT_PATTERN = {
        0: 2.0,   # Regular intervals
        1: 1.5,   # Periodic packets
        2: 1.5,   # C2 responses
        15: 2.5,  # Regular IAT (beaconing)
        35: 2.0,  # Persistent connections
    }
    
    INFILTRATION_PATTERN = {
        0: 3.0,   # Long duration (persistence)
        1: 1.0,   # Low packet count (stealth)
        2: 1.0,   # Low response
        6: 1.5,   # Low bandwidth
        40: 2.5,  # Unusual ports
    }
    
    # === Map ALL frontend attack types to patterns ===
    
    # DoS/DDoS attacks
    if 'DDoS' not in ATTACK_SAMPLES:
        ATTACK_SAMPLES['DDoS'] = create_attack_vector(DOS_PATTERN, 1.0)
    if 'DoS slowloris' not in ATTACK_SAMPLES:
        ATTACK_SAMPLES['DoS slowloris'] = create_attack_vector(DOS_PATTERN, 0.9)
    ATTACK_SAMPLES['DoS Hulk'] = create_attack_vector(DOS_PATTERN, 1.1)
    ATTACK_SAMPLES['DoS GoldenEye'] = create_attack_vector(DOS_PATTERN, 0.95)
    
    # Port Scanning
    if 'PortScan' not in ATTACK_SAMPLES:
        ATTACK_SAMPLES['PortScan'] = create_attack_vector(PORTSCAN_PATTERN, 1.0)
    
    # Web Attacks
    ATTACK_SAMPLES['Web Attack - SQL Injection'] = create_attack_vector(WEB_ATTACK_PATTERN, 1.0)
    ATTACK_SAMPLES['Web Attack - XSS'] = create_attack_vector(WEB_ATTACK_PATTERN, 0.9)
    ATTACK_SAMPLES['Web Attack - Brute Force'] = create_attack_vector({**WEB_ATTACK_PATTERN, **BRUTE_FORCE_PATTERN}, 0.95)
    ATTACK_SAMPLES['Web Attack - Command Injection'] = create_attack_vector(WEB_ATTACK_PATTERN, 1.05)
    ATTACK_SAMPLES['Web Attack - XXE'] = create_attack_vector(WEB_ATTACK_PATTERN, 0.85)
    ATTACK_SAMPLES['Web Attack - SSRF'] = create_attack_vector(WEB_ATTACK_PATTERN, 0.88)
    ATTACK_SAMPLES['Web Attack - Deserialization'] = create_attack_vector(WEB_ATTACK_PATTERN, 0.92)
    
    # Brute Force attacks
    if 'FTP-Patator' not in ATTACK_SAMPLES:
        ATTACK_SAMPLES['FTP-Patator'] = create_attack_vector(BRUTE_FORCE_PATTERN, 1.0)
    ATTACK_SAMPLES['SSH-Patator'] = create_attack_vector(BRUTE_FORCE_PATTERN, 0.95)
    ATTACK_SAMPLES['Brute Force'] = create_attack_vector(BRUTE_FORCE_PATTERN, 1.0)
    ATTACK_SAMPLES['Credential Stuffing'] = create_attack_vector(BRUTE_FORCE_PATTERN, 0.9)
    
    # Bot/C2 attacks
    ATTACK_SAMPLES['Bot'] = create_attack_vector(BOT_PATTERN, 1.0)
    ATTACK_SAMPLES['C2 Beacon'] = create_attack_vector(BOT_PATTERN, 0.9)
    ATTACK_SAMPLES['Botnet'] = create_attack_vector(BOT_PATTERN, 1.05)
    
    # Session/Auth attacks
    ATTACK_SAMPLES['Session Hijacking'] = create_attack_vector({**WEB_ATTACK_PATTERN, 20: 2.0}, 0.85)
    ATTACK_SAMPLES['Token Replay'] = create_attack_vector({**WEB_ATTACK_PATTERN, 20: 1.8}, 0.80)
    
    # Malware attacks
    ATTACK_SAMPLES['Ransomware'] = create_attack_vector({**BOT_PATTERN, **INFILTRATION_PATTERN}, 1.0)
    ATTACK_SAMPLES['Fileless Malware'] = create_attack_vector(INFILTRATION_PATTERN, 0.9)
    
    # Network attacks
    ATTACK_SAMPLES['DNS Tunneling'] = create_attack_vector({**INFILTRATION_PATTERN, 40: 2.0}, 0.95)
    ATTACK_SAMPLES['ARP Spoofing'] = create_attack_vector({0: 1.0, 10: 3.0, 30: 2.5}, 0.9)
    ATTACK_SAMPLES['MITM'] = create_attack_vector({**INFILTRATION_PATTERN, 35: 2.5}, 0.88)
    ATTACK_SAMPLES['IP Spoofing'] = create_attack_vector({**DOS_PATTERN, 30: 2.5}, 0.85)
    
    # Infiltration
    ATTACK_SAMPLES['Infiltration'] = create_attack_vector(INFILTRATION_PATTERN, 1.0)
    
    # Ensure BENIGN has low values
    if 'BENIGN' not in ATTACK_SAMPLES:
        benign = np.zeros(n_features)
        benign += np.random.uniform(-0.3, 0.3, n_features)
        ATTACK_SAMPLES['BENIGN'] = benign.tolist()
    
    # Save all samples
    print(f"\n=== SAVING {len(ATTACK_SAMPLES)} ATTACK SAMPLES ===")
    for name in sorted(ATTACK_SAMPLES.keys()):
        print(f"  - {name}")
    
    joblib.dump(ATTACK_SAMPLES, samples_path)
    print(f"\nSaved to {samples_path}")
    
    # Verify
    loaded = joblib.load(samples_path)
    print(f"Verification: {len(loaded)} samples loaded")

if __name__ == '__main__':
    main()
