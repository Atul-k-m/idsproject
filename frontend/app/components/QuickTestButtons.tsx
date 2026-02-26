"use client";
import React from 'react';
import { Zap } from 'lucide-react';

interface QuickTestButtonsProps {
    onSelectCase: (features: number[]) => void;
}

const TEST_CASES = [
    { name: 'Normal HTTP', type: 'benign', color: 'bg-emerald-500', features: [0, 80, 1, 0.5, 100, 200, 0, 0, 0, 1, ...Array(68).fill(0)] },
    { name: 'DDoS Pattern', type: 'attack', color: 'bg-red-500', features: [1, 53, 10000, 0.9, 50000, 10000, 1, 1, 0, 0, ...Array(68).fill(0.8)] },
    { name: 'Port Scan', type: 'attack', color: 'bg-orange-500', features: [1, 0, 100, 0.1, 0, 0, 0, 0, 1, 0, ...Array(68).fill(0.2)] },
    { name: 'SQL Injection', type: 'attack', color: 'bg-amber-500', features: [0, 80, 5, 0.7, 500, 100, 0, 0, 0, 1, ...Array(68).fill(0.5)] },
    { name: 'Brute Force', type: 'attack', color: 'bg-accent-primary', features: [1, 22, 500, 0.8, 100, 50, 1, 0, 0, 0, ...Array(68).fill(0.6)] },
    { name: 'Random Benign', type: 'benign', color: 'bg-accent-sage', features: Array(78).fill(0).map(() => Math.random() * 0.3) },
];

const QuickTestButtons: React.FC<QuickTestButtonsProps> = ({ onSelectCase }) => {
    return (
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
            {TEST_CASES.map((testCase) => (
                <button
                    key={testCase.name}
                    onClick={() => onSelectCase(testCase.features)}
                    className="group p-3 rounded-lg text-left transition-all duration-200 border border-white/5 bg-surface/60 hover:border-accent-coral/30 hover:bg-surface-hover hover:shadow-md"
                >
                    <div className="flex items-center gap-2 mb-1">
                        <div className={`w-2 h-2 rounded-full ${testCase.color}`} />
                        <span className="text-xs font-medium text-txt-primary group-hover:text-accent-primary transition-colors">
                            {testCase.name}
                        </span>
                    </div>
                    <div className="flex items-center gap-1 text-[10px] text-txt-disabled">
                        <Zap className="w-2.5 h-2.5" />
                        <span className="uppercase">{testCase.type}</span>
                    </div>
                </button>
            ))}
        </div>
    );
};

export default QuickTestButtons;
