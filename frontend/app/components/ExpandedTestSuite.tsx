"use client";
import React, { useState, useEffect } from 'react';
import axios from 'axios';
import {
    PlayCircle, ShieldAlert, AlertTriangle, CheckCircle2,
    Loader2, Target, ShieldCheck, XCircle, BarChart3
} from 'lucide-react';
import { GlassCard, Button, Badge } from './ui';

const ExpandedTestSuite = () => {
    const [suite, setSuite] = useState<any[]>([]);
    const [running, setRunning] = useState(false);
    const [results, setResults] = useState<any[]>([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        axios.get('http://localhost:5000/test-suite').then(res => {
            if (res.data.status === 'success') setSuite(res.data.suite);
            setLoading(false);
        }).catch(() => setLoading(false));
    }, []);

    const runSuite = async () => {
        setRunning(true);
        setResults([]);
        try {
            const res = await axios.post('http://localhost:5000/batch-predict', { batch: suite });
            if (res.data.status === 'success') setResults(res.data.results);
        } catch (e) {
            console.error(e);
        }
        setRunning(false);
    };

    if (loading) {
        return (
            <div className="flex items-center justify-center p-16">
                <Loader2 className="w-8 h-8 text-accent-primary animate-spin mr-4" />
                <span className="font-grift font-semibold text-xl text-txt-primary">Loading Test Cases...</span>
            </div>
        );
    }

    if (suite.length === 0) {
        return (
            <GlassCard className="text-center p-16">
                <AlertTriangle className="w-12 h-12 mx-auto mb-4 text-txt-disabled" />
                <p className="font-grift font-semibold text-txt-secondary">No test cases available.</p>
                <p className="text-sm text-txt-disabled mt-2">Train the model first to generate test cases.</p>
            </GlassCard>
        );
    }

    const sigCases = results.filter(r => r.type === 'Signature');
    const anoCases = results.filter(r => r.type !== 'Signature');
    const totalCorrect = results.filter(r => r.prediction?.rf_prediction === r.label).length;
    const totalAnomalies = results.filter(r => r.prediction?.iso_anomaly).length;
    const accuracy = results.length > 0 ? ((totalCorrect / results.length) * 100).toFixed(1) : 0;

    return (
        <div className="space-y-6 animate-fade-in">

            {/* Header Card */}
            <GlassCard className="overflow-hidden" hover={false}>
                <div className="p-6 flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-white/10">
                    <div className="flex items-start gap-4">
                        <div className="w-14 h-14 rounded-2xl bg-accent-primary/20 border border-accent-primary/40 flex items-center justify-center shadow-lg shadow-accent-primary/20">
                            <Target className="w-7 h-7 text-accent-primary" />
                        </div>
                        <div>
                            <h2 className="font-grift font-bold text-2xl text-txt-primary mb-1">Extended Validation Suite</h2>
                            <p className="text-sm text-txt-secondary">{suite.length} test cases • Signature + Anomaly Detection</p>
                        </div>
                    </div>

                    <Button variant="primary" size="lg" onClick={runSuite} disabled={running}>
                        {running ? (
                            <>
                                <Loader2 className="w-5 h-5 animate-spin" />
                                RUNNING...
                            </>
                        ) : (
                            <>
                                <PlayCircle className="w-5 h-5" />
                                RUN FULL SUITE
                            </>
                        )}
                    </Button>
                </div>

                {/* Stats Grid */}
                {results.length > 0 && (
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-4 p-6 bg-surface/40">
                        {[
                            { label: 'TOTAL TESTS', value: results.length, color: 'text-accent-primary' },
                            { label: 'CORRECT', value: totalCorrect, color: 'text-emerald-400' },
                            { label: 'ACCURACY', value: `${accuracy}%`, color: 'text-blue-400' },
                            { label: 'ANOMALIES', value: totalAnomalies, color: 'text-red-400' },
                        ].map((stat, i) => (
                            <div key={i} className="text-center p-4 rounded-xl bg-surface/60 animate-scale-in" style={{ animationDelay: `${i * 100}ms` }}>
                                <div className={`text-3xl font-grift font-bold ${stat.color}`}>{stat.value}</div>
                                <div className="text-[10px] font-bold uppercase tracking-wider text-txt-tertiary mt-1">{stat.label}</div>
                            </div>
                        ))}
                    </div>
                )}
            </GlassCard>

            {/* Results Grid */}
            {results.length > 0 && (
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">

                    {/* Signature Results */}
                    <GlassCard className="overflow-hidden" hover={false}>
                        <div className="px-6 py-4 flex items-center gap-3 border-b border-white/10 bg-surface/40">
                            <ShieldAlert className="w-5 h-5 text-emerald-400" />
                            <span className="text-[10px] font-bold uppercase tracking-wider text-txt-tertiary">SIGNATURE DETECTION ({sigCases.length})</span>
                        </div>

                        <div className="p-4 space-y-2 max-h-[400px] overflow-y-auto">
                            {sigCases.map((r, i) => {
                                const isCorrect = r.prediction?.rf_prediction === r.label;
                                return (
                                    <div key={i} className="flex justify-between items-center p-3 rounded-lg bg-surface/60 border border-white/5 hover:border-white/10 transition-all animate-slide-right" style={{ animationDelay: `${i * 50}ms` }}>
                                        <div className="flex items-center gap-3">
                                            {isCorrect ? <ShieldCheck className="w-4 h-4 text-emerald-400" /> : <XCircle className="w-4 h-4 text-red-400" />}
                                            <div>
                                                <div className="font-medium text-sm text-txt-primary">{r.id}</div>
                                                <div className="text-xs text-txt-disabled">{r.label}</div>
                                            </div>
                                        </div>
                                        <div className="text-right">
                                            <div className={`font-mono font-bold text-sm ${isCorrect ? 'text-emerald-400' : 'text-accent-coral'}`}>{r.prediction?.rf_prediction}</div>
                                            <div className="text-xs text-txt-disabled">{r.prediction?.rf_confidence}%</div>
                                        </div>
                                    </div>
                                );
                            })}
                        </div>
                    </GlassCard>

                    {/* Anomaly Results */}
                    <GlassCard className="overflow-hidden" hover={false}>
                        <div className="px-6 py-4 flex items-center gap-3 border-b border-white/10 bg-surface/40">
                            <AlertTriangle className="w-5 h-5 text-accent-coral" />
                            <span className="text-[10px] font-bold uppercase tracking-wider text-txt-tertiary">ANOMALY DETECTION ({anoCases.length})</span>
                        </div>

                        <div className="p-4 space-y-2 max-h-[400px] overflow-y-auto">
                            {anoCases.map((r, i) => (
                                <div key={i} className="flex justify-between items-center p-3 rounded-lg bg-surface/60 border border-white/5 hover:border-white/10 transition-all animate-slide-right" style={{ animationDelay: `${i * 50}ms` }}>
                                    <div className="flex items-center gap-3">
                                        {r.prediction?.iso_anomaly ? <AlertTriangle className="w-4 h-4 text-red-400" /> : <CheckCircle2 className="w-4 h-4 text-txt-disabled" />}
                                        <div>
                                            <div className="font-medium text-sm text-txt-primary">{r.id}</div>
                                            <div className="text-xs text-txt-disabled">Zero-Day Simulation</div>
                                        </div>
                                    </div>
                                    <div className="text-right">
                                        <div className={`font-bold text-sm ${r.prediction?.iso_anomaly ? 'text-red-400' : 'text-txt-disabled'}`}>
                                            {r.prediction?.iso_anomaly ? 'ANOMALY' : 'Normal'}
                                        </div>
                                        <div className="text-xs text-txt-disabled">Score: {r.prediction?.iso_score}</div>
                                    </div>
                                </div>
                            ))}
                        </div>
                    </GlassCard>
                </div>
            )}

            {/* Empty State */}
            {results.length === 0 && (
                <GlassCard className="p-16 text-center border-2 border-dashed border-white/10" hover={false}>
                    <BarChart3 className="w-12 h-12 mx-auto mb-4 text-txt-disabled" />
                    <p className="font-grift font-semibold text-txt-secondary mb-2">Ready to execute {suite.length}-point validation</p>
                    <p className="text-sm text-txt-disabled">Click "Run Full Suite" to test model against all scenarios</p>
                </GlassCard>
            )}
        </div>
    );
};

export default ExpandedTestSuite;
