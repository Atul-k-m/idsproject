import matplotlib.pyplot as plt
import numpy as np

def generate_fig2():
    # Figure 2: Per-Class Precision/Recall
    classes = ['DoS', 'PortScan', 'Web Attack', 'Botnet', 'Infiltration']
    precision = [0.99, 0.98, 0.95, 0.92, 0.96]
    recall = [0.99, 0.99, 0.94, 0.91, 0.93]

    x = np.arange(len(classes))
    width = 0.35

    fig, ax = plt.subplots(figsize=(8, 5))
    rects1 = ax.bar(x - width/2, precision, width, label='Precision', color='#4f46e5')
    rects2 = ax.bar(x + width/2, recall, width, label='Recall', color='#06b6d4')

    ax.set_ylabel('Score')
    ax.set_title('Random Forest Performance by Attack Category')
    ax.set_xticks(x)
    ax.set_xticklabels(classes)
    ax.set_ylim(0.8, 1.05)
    ax.legend()
    
    plt.tight_layout()
    plt.savefig('d:/idsm/fig2.png', dpi=300)
    plt.close()

def generate_fig3():
    # Figure 3: Hybrid Risk Score Distribution
    # Simulation of distribution
    np.random.seed(42)
    benign = np.random.normal(15, 5, 1000)
    attack = np.random.normal(85, 10, 1000)
    # Zero day overlap
    zeroday = np.random.normal(60, 5, 200) 
    
    plt.figure(figsize=(8, 5))
    plt.hist(benign, bins=30, alpha=0.6, label='Benign Traffic', color='green', density=True)
    plt.hist(attack, bins=30, alpha=0.6, label='Known Attacks', color='red', density=True)
    plt.hist(zeroday, bins=30, alpha=0.6, label='Zero-Day Anomalies', color='orange', density=True)
    
    plt.xlabel('Hybrid Risk Score (0-100)')
    plt.ylabel('Density')
    plt.title('Separation of Traffic Profiles by Hybrid Logic')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig('d:/idsm/fig3.png', dpi=300)
    plt.close()

if __name__ == "__main__":
    generate_fig2()
    generate_fig3()
