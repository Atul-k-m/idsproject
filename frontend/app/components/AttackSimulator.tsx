"use client";
import React, { useState } from 'react';
import axios from 'axios';
import { Crosshair, Loader2, AlertTriangle, CheckCircle } from 'lucide-react';
import { GlassCard, Button, Badge } from './ui';

const ATTACK_PRESETS = [
    { id: 'ddos', name: 'DDoS Attack', desc: 'High bandwidth volumetric attack', color: 'bg-red-500' },
    { id: 'portscan', name: 'Port Scan', desc: 'Network reconnaissance pattern', color: 'bg-orange-500' },
    { id: 'sqli', name: 'SQL Injection', desc: 'Database exploitation attempt', color: 'bg-amber-500' },
    { id: 'benign', name: 'Normal Traffic', desc: 'Legitimate network activity', color: 'bg-emerald-500' },
];

const AttackSimulator = () => {
    const [selected, setSelected] = useState<string | null>(null);
    const [loading, setLoading] = useState(false);
    const [result, setResult] = useState<any>(null);

    const runSimulation = async (type: string) => {
        setSelected(type);
        setLoading(true);
        setResult(null);

        try {
            const res = await axios.get(`http://localhost:5000/sample-features/${type}`);
            if (res.data.status === 'success') {
                const predRes = await axios.post('http://localhost:5000/predict', { features: res.data.features });
                if (predRes.data.status === 'success') {
                    setResult(predRes.data.prediction);
                }
            }
        } catch (e) {
            console.error('Simulation error:', e);
        }

        setLoading(false);
    };

    return (
        <GlassCard className="overflow-hidden" hover={false}>
            <div className="px-6 py-4 border-b border-white/10 flex items-center gap-3 bg-surface/40">
                <Crosshair className="w-5 h-5 text-accent-primary" />
                <div>
                    <h3 className="font-grift font-semibold text-txt-primary">Attack Simulator</h3>
                    <p className="text-xs text-txt-disabled">Select an attack profile to test detection</p>
                </div>
            </div>

            <div className="p-6">
                {/* Attack Preset Grid */}
                <div className="grid grid-cols-2 gap-3 mb-6">
                    {ATTACK_PRESETS.map((preset) => (
                        <button
                            key={preset.id}
                            onClick={() => runSimulation(preset.id)}
                            disabled={loading}
                            className={`
                p-4 rounded-xl text-left transition-all duration-200 border
                ${selected === preset.id
                                    ? 'border-accent-coral/50 bg-surface-hover'
                                    : 'border-white/5 bg-surface/60 hover:border-white/10 hover:bg-surface-hover'
                                }
              `}
                        >
                            <div className="flex items-center gap-2 mb-2">
                                <div className={`w-2 h-2 rounded-full ${preset.color}`} />
                                <span className="font-medium text-sm text-txt-primary">{preset.name}</span>
                            </div>
                            <p className="text-xs text-txt-disabled">{preset.desc}</p>
                        </button>
                    ))}
                </div>

                {/* Loading State */}
                {loading && (
                    <div className="flex items-center justify-center py-8">
                        <Loader2 className="w-6 h-6 text-accent-primary animate-spin mr-3" />
                        <span className="text-sm text-txt-secondary">Analyzing traffic pattern...</span>
                    </div>
                )}

                {/* Result Display */}
                {result && !loading && (
                    <div className={`
            p-5 rounded-xl animate-scale-in border
            ${result.risk_level === 'Low'
                            ? 'bg-emerald-500/10 border-emerald-500/30'
                            : 'bg-red-500/10 border-red-500/30'
                        }
          `}>
                        <div className="flex items-center gap-3 mb-3">
                            {result.risk_level === 'Low' ? (
                                <CheckCircle className="w-6 h-6 text-emerald-400" />
                            ) : (
                                <AlertTriangle className="w-6 h-6 text-red-400" />
                            )}
                            <div>
                                <div className="font-grift font-bold text-lg text-txt-primary">
                                    {result.risk_level === 'Low' ? 'Traffic Normal' : 'Threat Detected'}
                                </div>
                                <div className="text-xs text-txt-secondary">Classification: {result.rf_prediction}</div>
                            </div>
                        </div>

                        <div className="flex flex-wrap gap-2">
                            <Badge variant="neutral">RF: {result.rf_prediction}</Badge>
                            <Badge variant="peach">Confidence: {result.rf_confidence}%</Badge>
                            {result.iso_anomaly && <Badge variant="critical">Anomaly Detected</Badge>}
                        </div>
                    </div>
                )}
            </div>
        </GlassCard>
    );
};

export default AttackSimulator;
