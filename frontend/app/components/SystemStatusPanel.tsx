"use client";

import React, { useEffect, useState } from 'react';
import axios from 'axios';
import { GlassCard } from './ui';
import { CheckCircle2, XCircle, Activity, Database, Zap } from 'lucide-react';

interface SystemStatus {
    models: {
        loaded: { rf: boolean; iso: boolean; aa_rf: boolean; xgb: boolean; };
        persisted: { rf_model: boolean; iso_model: boolean; aa_rf_model: boolean; xgb_model: boolean; };
        aa_rf_enabled: boolean;
    };
    feature_extraction: {
        initialized: boolean;
        capture_running: boolean;
        active_flows: number;
        mode: string;
    };
    performance: {
        accuracy: number;
        f1_score: number;
        precision: number;
        recall: number;
    };
    sample_count: number;
    feature_count: number;
}

export default function SystemStatusPanel() {
    const [status, setStatus] = useState<SystemStatus | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        const fetchStatus = async () => {
            try {
                const res = await axios.get('http://localhost:5001/api/system_status', { timeout: 6000 });
                setStatus(res.data);
                setError(null);
            } catch (err: any) {
                const msg = err.code === 'ECONNABORTED'
                    ? 'Proxy timed out — is it running?'
                    : (err.response?.data?.error || 'Failed to reach proxy');
                setError(msg);
                console.error('system_status fetch error:', err.code, err.message);
            } finally {
                setLoading(false);
            }
        };

        fetchStatus();
        const interval = setInterval(fetchStatus, 5000);
        return () => clearInterval(interval);
    }, []);

    if (loading) {
        return (
            <GlassCard className="p-6">
                <div className="flex items-center gap-3 text-txt-secondary font-grift">
                    <div className="w-4 h-4 border-2 border-txt-tertiary border-t-transparent rounded-full animate-spin" />
                    Loading system status...
                </div>
            </GlassCard>
        );
    }

    if (error || !status) {
        return (
            <GlassCard className="p-6">
                <div className="text-accent-coral font-grift">{error || 'Failed to load system status'}</div>
                <div className="text-xs text-txt-tertiary mt-1">Make sure the proxy is running on port 5001</div>
            </GlassCard>
        );
    }

    const isRealTime = status.feature_extraction.capture_running;

    return (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {/* AA-RF Model Status */}
            <GlassCard className="p-5">
                <div className="flex items-center gap-3 mb-4">
                    {status.models.aa_rf_enabled ? (
                        <CheckCircle2 className="w-6 h-6 text-accent-sage" />
                    ) : (
                        <XCircle className="w-6 h-6 text-accent-coral" />
                    )}
                    <h3 className="font-grift font-bold text-lg text-txt-primary">AA-RF Model</h3>
                </div>

                <div className="space-y-3 text-sm">
                    <div className="flex justify-between items-center">
                        <span className="text-txt-tertiary uppercase text-xs tracking-wider">Status</span>
                        <span className={`font-grift font-bold ${status.models.aa_rf_enabled ? 'text-accent-sage' : 'text-txt-disabled'}`}>
                            {status.models.aa_rf_enabled ? 'ACTIVE' : 'NOT LOADED'}
                        </span>
                    </div>

                    <div className="flex justify-between items-center">
                        <span className="text-txt-tertiary uppercase text-xs tracking-wider">Persisted</span>
                        <span className={`font-semibold ${status.models.persisted.aa_rf_model ? 'text-accent-sage' : 'text-accent-coral'}`}>
                            {status.models.persisted.aa_rf_model ? '✓ Saved' : '✗ Missing'}
                        </span>
                    </div>

                    <div className="mt-4 pt-4 border-t-2 border-txt-primary">
                        <div className="text-xs text-txt-tertiary uppercase tracking-wider mb-2">Other Models</div>
                        <div className="flex gap-2">
                            {[
                                { key: 'rf', label: 'RF' },
                                { key: 'iso', label: 'ISO' },
                                { key: 'xgb', label: 'XGB' }
                            ].map(model => (
                                <div
                                    key={model.key}
                                    className={`px-2 py-1 text-xs font-bold border-2 ${status.models.loaded[model.key as keyof typeof status.models.loaded]
                                        ? 'border-accent-sage text-accent-sage bg-accent-sage/5'
                                        : 'border-txt-disabled text-txt-disabled bg-txt-disabled/5'
                                        }`}
                                >
                                    {model.label}
                                </div>
                            ))}
                        </div>
                    </div>
                </div>
            </GlassCard>

            {/* Feature Extraction Status */}
            <GlassCard className="p-5">
                <div className="flex items-center gap-3 mb-4">
                    <Activity className={`w-6 h-6 ${isRealTime ? 'text-accent-sage' : 'text-accent-coral'}`} />
                    <h3 className="font-grift font-bold text-lg text-txt-primary">Feature Extraction</h3>
                </div>

                <div className="space-y-3 text-sm">
                    <div className="flex justify-between items-center">
                        <span className="text-txt-tertiary uppercase text-xs tracking-wider">Mode</span>
                        <span className={`font-grift font-bold ${isRealTime ? 'text-accent-sage' : 'text-accent-coral'}`}>
                            {status.feature_extraction.mode}
                        </span>
                    </div>

                    <div className="flex justify-between items-center">
                        <span className="text-txt-tertiary uppercase text-xs tracking-wider">Active Flows</span>
                        <span className="font-mono font-bold text-accent-primary">
                            {status.feature_extraction.active_flows}
                        </span>
                    </div>

                    <div className="flex justify-between items-center">
                        <span className="text-txt-tertiary uppercase text-xs tracking-wider">Features</span>
                        <span className="font-mono text-txt-secondary">
                            {status.feature_count}
                        </span>
                    </div>

                    <div className="mt-4 pt-4 border-t-2 border-txt-primary">
                        {!isRealTime && (
                            <div className="bg-accent-coral/10 border-2 border-accent-coral text-accent-coral p-3 text-xs font-semibold">
                                ⚠️ Sample fallback active - Run backend with admin privileges for real-time mode
                            </div>
                        )}
                        {isRealTime && (
                            <div className="bg-accent-sage/10 border-2 border-accent-sage text-accent-sage p-3 text-xs font-semibold">
                                ✓ Real-time packet analysis active
                            </div>
                        )}
                    </div>
                </div>
            </GlassCard>

            {/* Model Performance */}
            <GlassCard className="p-5">
                <div className="flex items-center gap-3 mb-4">
                    <Zap className="w-6 h-6 text-accent-primary" />
                    <h3 className="font-grift font-bold text-lg text-txt-primary">Performance Metrics</h3>
                </div>

                <div className="grid grid-cols-2 gap-4">
                    <div>
                        <div className="text-xs text-txt-tertiary uppercase tracking-wider mb-1">Accuracy</div>
                        <div className="text-3xl font-grift font-bold text-accent-sage">
                            {(status.performance.accuracy * 100).toFixed(1)}%
                        </div>
                    </div>

                    <div>
                        <div className="text-xs text-txt-tertiary uppercase tracking-wider mb-1">F1-Score</div>
                        <div className="text-3xl font-grift font-bold text-accent-primary">
                            {status.performance.f1_score.toFixed(3)}
                        </div>
                    </div>

                    <div>
                        <div className="text-xs text-txt-tertiary uppercase tracking-wider mb-1">Precision</div>
                        <div className="text-xl font-grift font-bold text-accent-coral">
                            {status.performance.precision.toFixed(3)}
                        </div>
                    </div>

                    <div>
                        <div className="text-xs text-txt-tertiary uppercase tracking-wider mb-1">Recall</div>
                        <div className="text-xl font-grift font-bold text-txt-secondary">
                            {status.performance.recall.toFixed(3)}
                        </div>
                    </div>
                </div>
            </GlassCard>

            {/* System Info */}
            <GlassCard className="p-5">
                <div className="flex items-center gap-3 mb-4">
                    <Database className="w-6 h-6 text-txt-secondary" />
                    <h3 className="font-grift font-bold text-lg text-txt-primary">System Info</h3>
                </div>

                <div className="space-y-3 text-sm">
                    <div className="flex justify-between items-center">
                        <span className="text-txt-tertiary uppercase text-xs tracking-wider">Attack Samples</span>
                        <span className="font-mono font-bold text-txt-primary">{status.sample_count}</span>
                    </div>

                    <div className="flex justify-between items-center">
                        <span className="text-txt-tertiary uppercase text-xs tracking-wider">CIC Features</span>
                        <span className="font-mono font-bold text-txt-primary">{status.feature_count}</span>
                    </div>

                    <div className="mt-4 pt-4 border-t-2 border-txt-primary">
                        <div className="text-xs text-txt-tertiary uppercase tracking-wider mb-2">Implementation Status</div>
                        <div className="space-y-2 text-xs">
                            <div className="flex items-center gap-2">
                                <CheckCircle2 className="w-4 h-4 text-accent-sage" />
                                <span className="text-txt-secondary">Phase 1: AA-RF Persistence</span>
                            </div>
                            <div className="flex items-center gap-2">
                                <CheckCircle2 className="w-4 h-4 text-accent-sage" />
                                <span className="text-txt-secondary">Phase 2: Feature Extraction</span>
                            </div>
                        </div>
                    </div>
                </div>
            </GlassCard>
        </div>
    );
}
