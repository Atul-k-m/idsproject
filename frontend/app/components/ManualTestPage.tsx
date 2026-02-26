"use client";
import React, { useState } from 'react';
import axios from 'axios';
import { Beaker, AlertTriangle, CheckCircle, Loader2, Shield, Info, TrendingUp, Brain } from 'lucide-react';
import { GlassCard, Button } from './ui';

const ATTACK_PRESETS = [
    { id: 'ddos', name: 'DDoS Attack', desc: 'Flood attack', color: 'bg-red-500', attackType: 'Network' },
    { id: 'portscan', name: 'Port Scan', desc: 'Network reconnaissance', color: 'bg-orange-500', attackType: 'Network' },
    { id: 'sqli', name: 'SQL Injection', desc: 'Database attack', color: 'bg-amber-500', attackType: 'Web' },
    { id: 'benign', name: 'Normal Traffic', desc: 'Legitimate activity', color: 'bg-emerald-500', attackType: 'Benign' },
];

export default function ManualTestPage() {
    const [selected, setSelected] = useState<string | null>(null);
    const [loading, setLoading] = useState(false);
    const [result, setResult] = useState<any>(null);
    const [error, setError] = useState<string>('');

    const runTest = async (type: string) => {
        setSelected(type);
        setLoading(true);
        setResult(null);
        setError('');

        try {
            // Get sample features for this attack type
            const sampleRes = await axios.get(`http://localhost:5000/sample-features/${type}`);

            if (sampleRes.data.status !== 'success') {
                throw new Error('Failed to get sample features');
            }

            // Run prediction
            const predictRes = await axios.post('http://localhost:5000/predict', {
                features: sampleRes.data.features
            });

            if (predictRes.data.status === 'success') {
                setResult(predictRes.data.prediction);
            } else {
                throw new Error('Prediction failed');
            }
        } catch (e: any) {
            console.error('Test error:', e);
            setError(e.message || 'Backend not responding. Make sure backend is running on port 5000.');
        }

        setLoading(false);
    };

    return (
        <div className="p-4 md:p-8 max-w-6xl mx-auto animate-fade-in">

            {/* Header */}
            <div className="mb-8">
                <div className="flex items-center gap-3 mb-3">
                    <div className="w-12 h-12 bg-blue-200 border-2 border-blue-900 flex items-center justify-center">
                        <Beaker className="w-6 h-6 text-blue-900" />
                    </div>
                    <div>
                        <h1 className="font-grift font-bold text-3xl text-txt-primary">Manual Testing</h1>
                        <p className="text-txt-secondary">Test the IDS with pre-loaded attack samples</p>
                    </div>
                </div>

                <GlassCard className="p-4 bg-blue-50" hover={false}>
                    <div className="flex items-start gap-3">
                        <Info className="w-5 h-5 text-blue-600 flex-shrink-0 mt-0.5" />
                        <div className="text-sm text-txt-secondary">
                            <strong className="text-txt-primary">How it works:</strong> Select an attack type below to test how Sentinel IDS detects it.
                            Each preset loads a real attack sample from the CIC-IDS2017 dataset and runs it through all detection algorithms
                            (AA-RF, Ensemble IF, Zero-Day, XAI).
                        </div>
                    </div>
                </GlassCard>
            </div>

            {/* Attack Selection */}
            <div className="mb-8">
                <h2 className="font-grift font-bold text-xl text-txt-primary mb-4">Select Attack Type to Test</h2>

                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                    {ATTACK_PRESETS.map((preset) => (
                        <button
                            key={preset.id}
                            onClick={() => runTest(preset.id)}
                            disabled={loading}
                            className={`
                                p-5 text-left transition-all duration-200 border-2
                                ${selected === preset.id && !result
                                    ? 'border-accent-primary bg-accent-cream scale-105'
                                    : 'border-txt-primary bg-surface hover:bg-surface-elevated hover:-translate-y-1'
                                }
                                shadow-[3px_3px_0px_0px_#2D2A26]
                                hover:shadow-[5px_5px_0px_0px_#2D2A26]
                                disabled:opacity-50 disabled:cursor-not-allowed
                            `}
                        >
                            <div className="flex items-center gap-2 mb-2">
                                <div className={`w-3 h-3 rounded-full ${preset.color}`} />
                                <span className="font-grift font-bold text-txt-primary">{preset.name}</span>
                            </div>
                            <p className="text-xs text-txt-disabled mb-2">{preset.desc}</p>
                            <div className="text-[10px] font-bold text-txt-tertiary uppercase tracking-wider">
                                {preset.attackType}
                            </div>
                        </button>
                    ))}
                </div>
            </div>

            {/* Loading State */}
            {loading && (
                <GlassCard className="p-8 text-center animate-pulse" hover={false}>
                    <Loader2 className="w-8 h-8 text-accent-primary animate-spin mx-auto mb-4" />
                    <p className="font-grift font-semibold text-txt-primary">Running detection algorithms...</p>
                    <p className="text-sm text-txt-secondary mt-2">Testing with AA-RF, Ensemble IF, Zero-Day, and XAI</p>
                </GlassCard>
            )}

            {/* Error State */}
            {error && (
                <GlassCard className="p-6 border-l-4 border-l-red-500 bg-red-50" hover={false}>
                    <div className="flex items-start gap-3">
                        <AlertTriangle className="w-6 h-6 text-red-600 flex-shrink-0" />
                        <div>
                            <h3 className="font-grift font-bold text-txt-primary mb-2">Connection Error</h3>
                            <p className="text-sm text-txt-secondary mb-3">{error}</p>
                            <div className="bg-white border-2 border-txt-primary p-3 text-xs font-mono">
                                <strong>Fix:</strong> Make sure backend is running:<br />
                                <code className="text-accent-coral">cd d:\idsm\backend</code><br />
                                <code className="text-accent-coral">python app.py</code>
                            </div>
                        </div>
                    </div>
                </GlassCard>
            )}

            {/* Results Display */}
            {result && !loading && (
                <div className="space-y-6 animate-scale-in">

                    {/* Main Result Card */}
                    <GlassCard
                        className={`p-6 border-l-4 ${result.risk_level === 'Low'
                                ? 'border-l-emerald-500 bg-emerald-50'
                                : 'border-l-red-500 bg-red-50'
                            }`}
                        hover={false}
                    >
                        <div className="flex items-start gap-4 mb-6">
                            {result.risk_level === 'Low' ? (
                                <div className="w-16 h-16 bg-emerald-200 border-2 border-emerald-900 flex items-center justify-center rounded-lg flex-shrink-0">
                                    <CheckCircle className="w-8 h-8 text-emerald-900" />
                                </div>
                            ) : (
                                <div className="w-16 h-16 bg-red-200 border-2 border-red-900 flex items-center justify-center rounded-lg flex-shrink-0">
                                    <Shield className="w-8 h-8 text-red-900" />
                                </div>
                            )}

                            <div className="flex-1">
                                <h2 className="font-grift font-bold text-2xl text-txt-primary mb-2">
                                    {result.risk_level === 'Low' ? 'TRAFFIC NORMAL ✓' : 'THREAT DETECTED ⚠️'}
                                </h2>
                                <p className="text-txt-secondary text-lg mb-4">
                                    <strong>Classification:</strong> {result.rf_prediction || result.prediction || 'Unknown'}
                                </p>

                                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                                    <div className="bg-white border-2 border-txt-primary p-3">
                                        <div className="text-xs text-txt-tertiary uppercase tracking-wider mb-1">Confidence</div>
                                        <div className="text-2xl font-grift font-bold text-accent-primary">
                                            {result.rf_confidence || result.confidence || 0}%
                                        </div>
                                    </div>

                                    <div className="bg-white border-2 border-txt-primary p-3">
                                        <div className="text-xs text-txt-tertiary uppercase tracking-wider mb-1">Risk Level</div>
                                        <div className={`text-2xl font-grift font-bold ${result.risk_level === 'Critical' ? 'text-red-600' :
                                                result.risk_level === 'High' ? 'text-orange-600' :
                                                    result.risk_level === 'Medium' ? 'text-amber-600' : 'text-emerald-600'
                                            }`}>
                                            {result.risk_level}
                                        </div>
                                    </div>

                                    <div className="bg-white border-2 border-txt-primary p-3">
                                        <div className="text-xs text-txt-tertiary uppercase tracking-wider mb-1">Risk Score</div>
                                        <div className="text-2xl font-grift font-bold text-accent-coral">
                                            {result.risk_score || 0}
                                        </div>
                                    </div>

                                    <div className="bg-white border-2 border-txt-primary p-3">
                                        <div className="text-xs text-txt-tertiary uppercase tracking-wider mb-1">Anomaly</div>
                                        <div className="text-2xl font-grift font-bold">
                                            {result.iso_anomaly || result.is_anomaly ? '✓' : '✗'}
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>

                        {/* Algorithm Details */}
                        <div className="border-t-2 border-txt-tertiary pt-4 mt-4">
                            <h3 className="font-grift font-bold text-sm text-txt-primary mb-3 flex items-center gap-2">
                                <Brain className="w-4 h-4" />
                                Detection Method
                            </h3>
                            <p className="text-sm text-txt-secondary">
                                <strong>Algorithm:</strong> {result.method || 'Hybrid Ensemble'}
                            </p>
                            {result.iso_score !== undefined && (
                                <p className="text-sm text-txt-secondary mt-1">
                                    <strong>Anomaly Score:</strong> {result.iso_score}
                                    <span className="text-xs text-txt-disabled ml-2">(Negative = anomalous)</span>
                                </p>
                            )}
                        </div>

                        {/* Advanced Algorithm Info */}
                        {result.algorithms_used && (
                            <div className="border-t-2 border-txt-tertiary pt-4 mt-4">
                                <h3 className="font-grift font-bold text-sm text-txt-primary mb-3 flex items-center gap-2">
                                    <TrendingUp className="w-4 h-4" />
                                    Algorithms Used
                                </h3>
                                <div className="flex flex-wrap gap-2">
                                    {result.algorithms_used.aa_rf && (
                                        <span className="px-3 py-1 bg-purple-100 border border-purple-300 text-purple-900 text-xs font-bold rounded">
                                            AA-RF ✓
                                        </span>
                                    )}
                                    {result.algorithms_used.ensemble_if && (
                                        <span className="px-3 py-1 bg-blue-100 border border-blue-300 text-blue-900 text-xs font-bold rounded">
                                            Ensemble IF ✓
                                        </span>
                                    )}
                                    {result.algorithms_used.zero_day && (
                                        <span className="px-3 py-1 bg-emerald-100 border border-emerald-300 text-emerald-900 text-xs font-bold rounded">
                                            Zero-Day ✓
                                        </span>
                                    )}
                                    {result.algorithms_used.xai && (
                                        <span className="px-3 py-1 bg-amber-100 border border-amber-300 text-amber-900 text-xs font-bold rounded">
                                            XAI/SHAP ✓
                                        </span>
                                    )}
                                </div>
                            </div>
                        )}
                    </GlassCard>

                    {/* Test Another Button */}
                    <div className="text-center">
                        <Button
                            variant="primary"
                            size="lg"
                            onClick={() => {
                                setResult(null);
                                setSelected(null);
                            }}
                        >
                            <Beaker className="w-5 h-5" />
                            Test Another Attack
                        </Button>
                    </div>
                </div>
            )}

            {/* Initial State - No Test Run Yet */}
            {!result && !loading && !error && (
                <GlassCard className="p-12 text-center border-2 border-dashed border-txt-tertiary" hover={false}>
                    <Beaker className="w-16 h-16 text-txt-disabled mx-auto mb-4" />
                    <h3 className="font-grift font-bold text-xl text-txt-primary mb-2">Ready to Test</h3>
                    <p className="text-txt-secondary max-w-md mx-auto">
                        Click any attack type above to run it through Sentinel IDS and see how our advanced algorithms detect it.
                    </p>
                    <div className="mt-6 grid grid-cols-4 gap-4 max-w-2xl mx-auto">
                        <div className="text-center">
                            <div className="text-2xl font-grift font-bold text-purple-600">AA-RF</div>
                            <div className="text-xs text-txt-disabled">Adaptive Hybrid</div>
                        </div>
                        <div className="text-center">
                            <div className="text-2xl font-grift font-bold text-blue-600">3-IF</div>
                            <div className="text-xs text-txt-disabled">Ensemble</div>
                        </div>
                        <div className="text-center">
                            <div className="text-2xl font-grift font-bold text-emerald-600">ZD</div>
                            <div className="text-xs text-txt-disabled">Zero-Day</div>
                        </div>
                        <div className="text-center">
                            <div className="text-2xl font-grift font-bold text-amber-600">XAI</div>
                            <div className="text-xs text-txt-disabled">Explainable</div>
                        </div>
                    </div>
                </GlassCard>
            )}
        </div>
    );
}
