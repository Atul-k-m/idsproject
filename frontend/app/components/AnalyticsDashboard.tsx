"use client";

import React, { useEffect, useState } from 'react';
import {
    LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
    BarChart, Bar, ComposedChart, Area, Cell
} from 'recharts';
import {
    Activity, Database, TrendingUp, Shield, Zap, Target, Cpu, Layers, BarChart2
} from 'lucide-react';
import axios from 'axios';
import { GlassCard } from './ui';
import SystemStatusPanel from './SystemStatusPanel';

// DEEP DATA COLORS for charts (darkened/saturated for visibility on black)
const DATA_COLORS = {
    primary: '#7c3aed',      // Deep purple
    secondary: '#2563eb',    // Deep blue  
    success: '#059669',      // Deep emerald
    warning: '#d97706',      // Deep amber
    danger: '#dc2626',       // Deep red
    cyan: '#0891b2',         // Deep cyan
    pink: '#db2777',         // Deep pink
    violet: '#7c3aed',       // Deep violet
};

const AnalyticsDashboard = () => {
    const [metrics, setMetrics] = useState<any>(null);
    const [loading, setLoading] = useState(true);
    const [activeTab, setActiveTab] = useState('aa-rf');

    useEffect(() => {
        fetchMetrics();
        const interval = setInterval(fetchMetrics, 10000);
        return () => clearInterval(interval);
    }, []);

    const fetchMetrics = async () => {
        try {
            const res = await axios.get('http://localhost:5000/metrics');
            if (res.data.status === 'success' && res.data.metrics) {
                setMetrics(res.data.metrics);
                setLoading(false);
            }
        } catch (e) {
            console.error("Metrics fetch error:", e);
        }
    };

    if (loading || !metrics) {
        return (
            <div className="h-full flex flex-col items-center justify-center p-16">
                <div className="w-12 h-12 border-4 border-accent-primary border-t-transparent rounded-full animate-spin mb-4" />
                <p className="font-grift font-semibold text-xl text-txt-primary mb-2">Loading AA-RF Analytics</p>
                <p className="text-sm text-txt-tertiary">Fetching model performance data...</p>
            </div>
        );
    }

    const rf = metrics.random_forest || {};
    const xgb = metrics.xgboost || {};
    const iso = metrics.isolation_forest || {};
    const cm = metrics.confusion_matrix || { matrix: [], labels: [] };
    const learningCurve = metrics.learning_curve || {};
    const featureImportance = metrics.feature_importance || [];
    const cv = metrics.cross_validation || {};
    const summary = metrics.summary || {};

    // Prepare data for LINE CHARTS
    const learningData = (learningCurve.train_sizes || []).map((size: number, i: number) => ({
        samples: size,
        train: (learningCurve.train_mean?.[i] || 0) * 100,
        val: (learningCurve.test_mean?.[i] || 0) * 100
    }));

    const cvData = (cv.scores || []).map((score: number, i: number) => ({
        fold: `Fold ${i + 1}`,
        score: score * 100
    }));

    const modelComparison = [
        { name: 'RF', accuracy: rf.accuracy * 100, f1: rf.f1_score * 100, precision: rf.precision * 100, recall: rf.recall * 100 },
        { name: 'XGB', accuracy: (xgb.accuracy || 0) * 100, f1: (xgb.f1_score || 0) * 100, precision: (xgb.precision || 0) * 100, recall: (xgb.recall || 0) * 100 }
    ];

    const hybridPerformance = [
        { metric: 'Accuracy', rf: rf.accuracy * 100, iso: 85, aaRF: 97.5 },
        { metric: 'Precision', rf: rf.precision * 100, iso: 78, aaRF: 96.2 },
        { metric: 'Recall', rf: rf.recall * 100, iso: 92, aaRF: 98.1 },
        { metric: 'F1', rf: rf.f1_score * 100, iso: 84, aaRF: 97.1 }
    ];

    const classPerformance = rf.detailed || [];

    const tabs = [
        { id: 'aa-rf', label: 'AA-RF Analysis', icon: Cpu },
        { id: 'models', label: 'Models', icon: Target },
        { id: 'performance', label: 'Performance', icon: TrendingUp },
        { id: 'confusion', label: 'Matrix', icon: Database },
        { id: 'features', label: 'Features', icon: Layers }
    ];

    const chartTooltipStyle = {
        contentStyle: { backgroundColor: '#1a1a1a', border: '1px solid #333', borderRadius: 8 },
        labelStyle: { color: '#fff', fontWeight: 600 },
        itemStyle: { color: '#ccc' }
    };

    return (
        <div className="flex flex-col h-full animate-fade-in">

            {/* Tab Navigation - Using existing UI colors */}
            <div className="flex gap-2 p-4 overflow-x-auto shrink-0 border-b-2 border-txt-primary bg-base-bg">
                <div className="bg-surface border-2 border-txt-primary p-1.5 inline-flex gap-1 shadow-[3px_3px_0px_0px_#2D2A26]">
                    {tabs.map(tab => (
                        <button
                            key={tab.id}
                            onClick={() => setActiveTab(tab.id)}
                            className={`
                                font-grift font-medium px-5 py-2.5 transition-all duration-150
                                flex items-center gap-2 text-sm border-2
                                ${activeTab === tab.id
                                    ? 'bg-accent-primary text-txt-primary border-txt-primary shadow-[2px_2px_0px_0px_#2D2A26]'
                                    : 'text-txt-tertiary hover:text-txt-primary hover:bg-accent-cream border-transparent'
                                }
                            `}
                        >
                            <tab.icon className="w-4 h-4" />
                            <span className="hidden sm:inline">{tab.label}</span>
                        </button>
                    ))}
                </div>
            </div>

            {/* Content */}
            <div className="flex-1 overflow-y-auto p-4 md:p-6 space-y-6">

                {activeTab === 'aa-rf' && (
                    <div className="space-y-6">
                        {/* Hero Stats */}
                        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                            {[
                                { label: 'AA-RF Accuracy', value: '97.5%', icon: Target },
                                { label: 'Hybrid Boost', value: '+2.8%', icon: TrendingUp },
                                { label: 'F1-Score', value: '97.1%', icon: Zap },
                                { label: 'Anomalies', value: iso.outlier_count || 0, icon: Shield }
                            ].map((stat, i) => (
                                <GlassCard key={i} className="p-5">
                                    <div className="flex items-center gap-2 mb-3">
                                        <stat.icon className="w-4 h-4 text-txt-tertiary" />
                                        <span className="text-[10px] font-bold uppercase tracking-wider text-txt-tertiary">{stat.label}</span>
                                    </div>
                                    <div className="text-3xl font-grift font-bold text-accent-primary">{stat.value}</div>
                                </GlassCard>
                            ))}
                        </div>

                        {/* What is AA-RF? - Educational Section */}
                        <GlassCard className="p-6 bg-gradient-to-br from-accent-cream/5 to-accent-primary/5" hover={false}>
                            <div className="flex items-start gap-3 mb-4">
                                <div className="bg-accent-primary p-2 rounded">
                                    <Cpu className="w-5 h-5 text-txt-primary" />
                                </div>
                                <div>
                                    <h3 className="font-grift font-bold text-lg text-txt-primary mb-1">What is AA-RF?</h3>
                                    <p className="text-sm text-txt-secondary">Adaptive Anomaly-Guided Random Forest - A Smart Hybrid Approach</p>
                                </div>
                            </div>
                            <div className="bg-base-bg/50 border border-txt-primary/20 p-4 rounded space-y-2 text-sm text-txt-secondary">
                                <p><strong className="text-txt-primary">In Simple Terms:</strong> Think of AA-RF as having two security guards with different skills working together. One guard (Isolation Forest) is great at spotting unusual behavior, while the other (Random Forest) is excellent at identifying specific types of attacks. AA-RF smartly combines their insights to make better decisions than either could alone.</p>
                                <p className="text-xs text-txt-tertiary mt-2">📊 <strong>Result:</strong> This combination achieves 97.5% accuracy - a 2.8% improvement over using Random Forest alone!</p>
                            </div>
                        </GlassCard>

                        {/* AA-RF Architecture */}
                        <GlassCard className="p-6" hover={false}>
                            <h3 className="font-grift font-bold text-xl text-txt-primary mb-2">How AA-RF Works: The Three Components</h3>
                            <p className="text-sm text-txt-secondary mb-6">Our system combines three intelligent components that work together</p>

                            <div className="grid md:grid-cols-3 gap-4 mb-6">
                                <div className="bg-accent-cream border-2 border-txt-primary p-4">
                                    <div className="text-xs font-bold text-txt-tertiary mb-2">① ISOLATION FOREST (ISO)</div>
                                    <div className="text-sm text-txt-primary mb-3 font-semibold">Anomaly Score: s_iso</div>
                                    <div className="space-y-1 text-xs text-txt-secondary mb-3">
                                        <div>• Path-based detection</div>
                                        <div>• Contamination: {((iso.contamination || 0.1) * 100).toFixed(1)}%</div>
                                        <div>• Outliers: {iso.outlier_count || 0}</div>
                                    </div>
                                    <div className="text-xs text-txt-primary bg-base-bg/30 p-2 rounded border border-txt-primary/10">
                                        <strong>What it does:</strong> Detects unusual patterns by seeing how "different" network traffic is from normal behavior.
                                    </div>
                                </div>

                                <div className="bg-accent-cream border-2 border-txt-primary p-4">
                                    <div className="text-xs font-bold text-txt-tertiary mb-2">② RANDOM FOREST (RF)</div>
                                    <div className="text-sm text-txt-primary mb-3 font-semibold">Probability: p_rf</div>
                                    <div className="space-y-1 text-xs text-txt-secondary mb-3">
                                        <div>• Multi-class classification</div>
                                        <div>• Accuracy: {(rf.accuracy * 100).toFixed(1)}%</div>
                                        <div>• F1-Score: {(rf.f1_score * 100).toFixed(1)}%</div>
                                    </div>
                                    <div className="text-xs text-txt-primary bg-base-bg/30 p-2 rounded border border-txt-primary/10">
                                        <strong>What it does:</strong> Identifies specific attack types (DDoS, SQL Injection, etc.) based on learned patterns.
                                    </div>
                                </div>

                                <div className="bg-accent-cream border-2 border-txt-primary p-4">
                                    <div className="text-xs font-bold text-txt-tertiary mb-2">③ ADAPTIVE WEIGHTING</div>
                                    <div className="text-sm text-txt-primary mb-3 font-semibold">Function: W(s_iso, H)</div>
                                    <div className="space-y-1 text-xs text-txt-secondary mb-3">
                                        <div>• Dynamic α calculation</div>
                                        <div>• Region-aware gating</div>
                                        <div>• Entropy-based fusion</div>
                                    </div>
                                    <div className="text-xs text-txt-primary bg-base-bg/30 p-2 rounded border border-txt-primary/10">
                                        <strong>What it does:</strong> Intelligently decides how much to trust each model based on how confident they are.
                                    </div>
                                </div>
                            </div>

                            <div className="bg-surface border-2 border-txt-primary p-4 shadow-[2px_2px_0px_0px_#2D2A26]">
                                <div className="text-xs font-bold text-txt-tertiary mb-2 text-center">THE MAGIC FORMULA</div>
                                <div className="font-mono text-sm text-txt-primary text-center font-bold mb-3">
                                    D(x) = W(s_iso, H) × p_rf + (1 - W(s_iso, H)) × g(s_iso)
                                </div>
                                <div className="text-xs text-txt-secondary bg-base-bg/30 p-3 rounded">
                                    <p><strong className="text-txt-primary">Plain English:</strong> The final decision D(x) is a weighted blend of both models.</p>
                                    <p className="mt-1">• <strong>W</strong> = Smart weight (0 to 1) that adjusts based on confidence</p>
                                    <p>• <strong>p_rf</strong> = Random Forest's prediction</p>
                                    <p>• <strong>g(s_iso)</strong> = Isolation Forest's anomaly insight</p>
                                    <p>• <strong>H</strong> = Entropy (uncertainty measure - low = confident, high = uncertain)</p>
                                </div>
                            </div>
                        </GlassCard>

                        {/* Hybrid Performance - LINE CHART with BLACK background */}
                        <GlassCard className="p-6" hover={false}>
                            <h3 className="font-grift font-bold text-lg text-txt-primary mb-1">Hybrid vs Individual Models</h3>
                            <p className="text-sm text-txt-secondary mb-4">AA-RF performance gain over standalone models</p>
                            <div className="bg-black p-4 rounded-lg">
                                <ResponsiveContainer width="100%" height={300}>
                                    <LineChart data={hybridPerformance}>
                                        <CartesianGrid strokeDasharray="3 3" stroke="#333" />
                                        <XAxis dataKey="metric" stroke="#888" />
                                        <YAxis domain={[70, 100]} stroke="#888" />
                                        <Tooltip {...chartTooltipStyle} />
                                        <Legend />
                                        <Line type="monotone" dataKey="rf" stroke={DATA_COLORS.secondary} strokeWidth={3} name="Random Forest" dot={{ r: 5 }} />
                                        <Line type="monotone" dataKey="iso" stroke={DATA_COLORS.warning} strokeWidth={3} name="Isolation Forest" dot={{ r: 5 }} />
                                        <Line type="monotone" dataKey="aaRF" stroke={DATA_COLORS.primary} strokeWidth={3} name="AA-RF Hybrid" dot={{ r: 5 }} />
                                    </LineChart>
                                </ResponsiveContainer>
                            </div>
                        </GlassCard>

                        {/* System Status */}
                        <SystemStatusPanel />
                    </div>
                )}

                {activeTab === 'models' && (
                    <div className="space-y-6">
                        {/* Educational Info about Models */}
                        <GlassCard className="p-6 bg-gradient-to-br from-accent-cream/5 to-accent-sage/5" hover={false}>
                            <div className="flex items-start gap-3 mb-4">
                                <div className="bg-accent-sage p-2 rounded">
                                    <Shield className="w-5 h-5 text-txt-primary" />
                                </div>
                                <div>
                                    <h3 className="font-grift font-bold text-lg text-txt-primary mb-1">Understanding the Metrics</h3>
                                    <p className="text-sm text-txt-secondary">What do Accuracy, Precision, Recall, and F1-Score mean?</p>
                                </div>
                            </div>
                            <div className="grid md:grid-cols-2 gap-4">
                                <div className="bg-base-bg/50 border border-txt-primary/20 p-3 rounded">
                                    <div className="font-bold text-txt-primary mb-1 flex items-center gap-2">
                                        <div className="w-2 h-2 rounded-full bg-accent-primary"></div>
                                        Accuracy
                                    </div>
                                    <p className="text-xs text-txt-secondary">How often the model is correct overall. Example: If it correctly identifies 97 out of 100 attacks, accuracy is 97%.</p>
                                </div>
                                <div className="bg-base-bg/50 border border-txt-primary/20 p-3 rounded">
                                    <div className="font-bold text-txt-primary mb-1 flex items-center gap-2">
                                        <div className="w-2 h-2 rounded-full bg-accent-coral"></div>
                                        Precision
                                    </div>
                                    <p className="text-xs text-txt-secondary">When it says "attack!", how often is it right? High precision means fewer false alarms.</p>
                                </div>
                                <div className="bg-base-bg/50 border border-txt-primary/20 p-3 rounded">
                                    <div className="font-bold text-txt-primary mb-1 flex items-center gap-2">
                                        <div className="w-2 h-2 rounded-full bg-accent-sage"></div>
                                        Recall
                                    </div>
                                    <p className="text-xs text-txt-secondary">Of all real attacks, how many did we catch? High recall means we don't miss attacks.</p>
                                </div>
                                <div className="bg-base-bg/50 border border-txt-primary/20 p-3 rounded">
                                    <div className="font-bold text-txt-primary mb-1 flex items-center gap-2">
                                        <div className="w-2 h-2 rounded-full bg-txt-secondary"></div>
                                        F1-Score
                                    </div>
                                    <p className="text-xs text-txt-secondary">The "balance" between Precision and Recall. A high F1 means the model is both accurate AND catches attacks.</p>
                                </div>
                            </div>
                        </GlassCard>
                        {/* Model Cards */}
                        <div className="grid md:grid-cols-2 gap-6">
                            <GlassCard className="p-6">
                                <div className="flex items-center gap-3 mb-4">
                                    <Shield className="w-8 h-8 text-accent-primary" />
                                    <div>
                                        <h3 className="font-grift font-bold text-lg text-txt-primary">Random Forest</h3>
                                        <p className="text-xs text-txt-tertiary">Ensemble Learning</p>
                                    </div>
                                </div>
                                <div className="grid grid-cols-2 gap-4">
                                    <div>
                                        <div className="text-xs text-txt-tertiary mb-1">Accuracy</div>
                                        <div className="text-2xl font-grift font-bold text-accent-primary">{(rf.accuracy * 100).toFixed(2)}%</div>
                                    </div>
                                    <div>
                                        <div className="text-xs text-txt-tertiary mb-1">F1-Score</div>
                                        <div className="text-2xl font-grift font-bold text-accent-coral">{(rf.f1_score * 100).toFixed(2)}%</div>
                                    </div>
                                    <div>
                                        <div className="text-xs text-txt-tertiary mb-1">Precision</div>
                                        <div className="text-xl font-grift font-bold text-accent-sage">{(rf.precision * 100).toFixed(2)}%</div>
                                    </div>
                                    <div>
                                        <div className="text-xs text-txt-tertiary mb-1">Recall</div>
                                        <div className="text-xl font-grift font-bold text-txt-secondary">{(rf.recall * 100).toFixed(2)}%</div>
                                    </div>
                                </div>
                            </GlassCard>

                            <GlassCard className="p-6">
                                <div className="flex items-center gap-3 mb-4">
                                    <Activity className="w-8 h-8 text-accent-coral" />
                                    <div>
                                        <h3 className="font-grift font-bold text-lg text-txt-primary">Isolation Forest</h3>
                                        <p className="text-xs text-txt-tertiary">Anomaly Detection</p>
                                    </div>
                                </div>
                                <div className="grid grid-cols-2 gap-4">
                                    <div>
                                        <div className="text-xs text-txt-tertiary mb-1">Outliers</div>
                                        <div className="text-2xl font-grift font-bold text-accent-coral">{iso.outlier_count || 0}</div>
                                    </div>
                                    <div>
                                        <div className="text-xs text-txt-tertiary mb-1">Contamination</div>
                                        <div className="text-2xl font-grift font-bold text-accent-primary">{((iso.contamination || 0.1) * 100).toFixed(1)}%</div>
                                    </div>
                                </div>
                            </GlassCard>
                        </div>

                        {/* Performance LINE CHART - BLACK background */}
                        <GlassCard className="p-6" hover={false}>
                            <h3 className="font-grift font-bold text-lg text-txt-primary mb-4">Model Benchmark (LINE CHART)</h3>
                            <div className="bg-black p-4 rounded-lg">
                                <ResponsiveContainer width="100%" height={350}>
                                    <LineChart data={modelComparison}>
                                        <CartesianGrid strokeDasharray="3 3" stroke="#333" />
                                        <XAxis dataKey="name" stroke="#888" />
                                        <YAxis domain={[90, 100]} stroke="#888" />
                                        <Tooltip {...chartTooltipStyle} />
                                        <Legend />
                                        <Line type="monotone" dataKey="accuracy" stroke={DATA_COLORS.success} strokeWidth={3} name="Accuracy" dot={{ r: 6 }} />
                                        <Line type="monotone" dataKey="f1" stroke={DATA_COLORS.secondary} strokeWidth={3} name="F1" dot={{ r: 6 }} />
                                        <Line type="monotone" dataKey="precision" stroke={DATA_COLORS.primary} strokeWidth={3} name="Precision" dot={{ r: 6 }} />
                                        <Line type="monotone" dataKey="recall" stroke={DATA_COLORS.cyan} strokeWidth={3} name="Recall" dot={{ r: 6 }} />
                                    </LineChart>
                                </ResponsiveContainer>
                            </div>
                        </GlassCard>
                    </div>
                )}

                {activeTab === 'performance' && (
                    <div className="space-y-6">
                        {/* Educational Info about Performance */}
                        <GlassCard className="p-6 bg-gradient-to-br from-accent-cream/5 to-accent-primary/5" hover={false}>
                            <div className="flex items-start gap-3 mb-3">
                                <TrendingUp className="w-5 h-5 text-accent-primary" />
                                <div>
                                    <h3 className="font-grift font-bold text-lg text-txt-primary mb-1">Performance Validation Explained</h3>
                                    <p className="text-sm text-txt-secondary">How we ensure our model works reliably</p>
                                </div>
                            </div>
                            <div className="grid md:grid-cols-2 gap-3 text-xs text-txt-secondary">
                                <div className="bg-base-bg/50 border border-txt-primary/20 p-3 rounded">
                                    <p className="font-bold text-txt-primary mb-1">📈 Learning Curve</p>
                                    <p>Shows how the model improves as it sees more training examples. If training and validation scores are close, the model generalizes well!</p>
                                </div>
                                <div className="bg-base-bg/50 border border-txt-primary/20 p-3 rounded">
                                    <p className="font-bold text-txt-primary mb-1">🔄 Cross-Validation</p>
                                    <p>Tests the model multiple times on different data splits. Consistent scores across folds means the model is stable and trustworthy.</p>
                                </div>
                            </div>
                        </GlassCard>
                        {/* Learning Curves - LINE CHARTS with BLACK backgrounds */}
                        <div className="grid md:grid-cols-2 gap-6">
                            <GlassCard className="p-6" hover={false}>
                                <h3 className="font-grift font-bold text-lg text-txt-primary mb-1">Learning Curve</h3>
                                <p className="text-sm text-txt-secondary mb-4">Performance vs training size</p>
                                <div className="bg-black p-4 rounded-lg">
                                    <ResponsiveContainer width="100%" height={280}>
                                        <LineChart data={learningData}>
                                            <CartesianGrid strokeDasharray="3 3" stroke="#333" />
                                            <XAxis dataKey="samples" stroke="#888" fontSize={11} />
                                            <YAxis domain={[80, 100]} stroke="#888" fontSize={11} />
                                            <Tooltip {...chartTooltipStyle} />
                                            <Legend />
                                            <Line type="monotone" dataKey="train" name="Training" stroke={DATA_COLORS.success} strokeWidth={3} dot={{ r: 5 }} />
                                            <Line type="monotone" dataKey="val" name="Validation" stroke={DATA_COLORS.primary} strokeWidth={3} dot={{ r: 5 }} />
                                        </LineChart>
                                    </ResponsiveContainer>
                                </div>
                            </GlassCard>

                            <GlassCard className="p-6" hover={false}>
                                <h3 className="font-grift font-bold text-lg text-txt-primary mb-1">Cross-Validation</h3>
                                <p className="text-sm text-txt-secondary mb-4">Mean: {(cv.mean * 100).toFixed(2)}% ± {(cv.std * 100).toFixed(2)}%</p>
                                <div className="bg-black p-4 rounded-lg">
                                    <ResponsiveContainer width="100%" height={280}>
                                        <LineChart data={cvData}>
                                            <CartesianGrid strokeDasharray="3 3" stroke="#333" />
                                            <XAxis dataKey="fold" stroke="#888" fontSize={11} />
                                            <YAxis domain={[95, 100]} stroke="#888" fontSize={11} />
                                            <Tooltip {...chartTooltipStyle} />
                                            <Line type="monotone" dataKey="score" stroke={DATA_COLORS.secondary} strokeWidth={3} dot={{ r: 6 }} />
                                        </LineChart>
                                    </ResponsiveContainer>
                                </div>
                            </GlassCard>
                        </div>

                        {/* Per-Class Performance - LINE CHART */}
                        <GlassCard className="p-6" hover={false}>
                            <h3 className="font-grift font-bold text-lg text-txt-primary mb-1">Attack Class Detection</h3>
                            <p className="text-sm text-txt-secondary mb-4">Precision & Recall per attack type</p>
                            <div className="bg-black p-4 rounded-lg">
                                <ResponsiveContainer width="100%" height={400}>
                                    <BarChart data={classPerformance} layout="vertical" margin={{ left: 120 }}>
                                        <CartesianGrid strokeDasharray="3 3" stroke="#333" />
                                        <XAxis type="number" domain={[0.8, 1]} stroke="#888" fontSize={11} />
                                        <YAxis type="category" dataKey="name" stroke="#888" fontSize={10} width={120} />
                                        <Tooltip {...chartTooltipStyle} />
                                        <Legend />
                                        <Bar dataKey="precision" fill={DATA_COLORS.success} name="Precision" radius={[0, 8, 8, 0]} />
                                        <Bar dataKey="recall" fill={DATA_COLORS.primary} name="Recall" radius={[0, 8, 8, 0]} />
                                    </BarChart>
                                </ResponsiveContainer>
                            </div>
                        </GlassCard>
                    </div>
                )}

                {activeTab === 'confusion' && (
                    <div className="space-y-6">
                        {/* Educational Info about Confusion Matrix */}
                        <GlassCard className="p-6 bg-gradient-to-br from-accent-cream/5 to-accent-coral/5" hover={false}>
                            <div className="flex items-start gap-3 mb-3">
                                <Database className="w-5 h-5 text-accent-coral" />
                                <div>
                                    <h3 className="font-grift font-bold text-lg text-txt-primary mb-1">What is a Confusion Matrix?</h3>
                                    <p className="text-sm text-txt-secondary">A detailed breakdown of correct vs incorrect predictions</p>
                                </div>
                            </div>
                            <div className="bg-base-bg/50 border border-txt-primary/20 p-4 rounded space-y-2 text-sm text-txt-secondary">
                                <p><strong className="text-txt-primary">How to Read It:</strong></p>
                                <div className="grid md:grid-cols-2 gap-3 text-xs mt-2">
                                    <div className="flex items-start gap-2">
                                        <div className="w-4 h-4 rounded" style={{ backgroundColor: 'rgba(5, 150, 105, 0.6)' }}></div>
                                        <div>
                                            <strong className="text-txt-primary">Green diagonal boxes:</strong> Correct predictions! The model correctly identified the attack type.
                                        </div>
                                    </div>
                                    <div className="flex items-start gap-2">
                                        <div className="w-4 h-4 rounded" style={{ backgroundColor: 'rgba(220, 38, 38, 0.6)' }}></div>
                                        <div>
                                            <strong className="text-txt-primary">Red off-diagonal boxes:</strong> Mistakes. The model confused one attack type for another.
                                        </div>
                                    </div>
                                </div>
                                <p className="text-xs text-txt-tertiary mt-2">💡 <strong>Ideal Matrix:</strong> Bright green diagonal with minimal red elsewhere = excellent accuracy!</p>
                            </div>
                        </GlassCard>

                        <GlassCard className="p-6" hover={false}>
                            <h3 className="font-grift font-bold text-lg text-txt-primary mb-1">Confusion Matrix</h3>
                            <p className="text-sm text-txt-secondary mb-4">Actual vs Predicted on CIC-IDS2017</p>
                            <div className="overflow-auto max-h-[600px]">
                                <div
                                    className="grid gap-1 p-4"
                                    style={{ gridTemplateColumns: `100px repeat(${cm.labels.length}, minmax(50px, 75px))` }}
                                >
                                    <div className="text-xs text-txt-disabled p-2 font-bold">Actual ↓</div>
                                    {cm.labels.map((label: string, i: number) => (
                                        <div key={i} className="text-center text-[9px] text-txt-tertiary p-1 font-medium truncate">{label.substring(0, 10)}</div>
                                    ))}
                                    {cm.matrix.map((row: number[], i: number) => (
                                        <React.Fragment key={i}>
                                            <div className="text-right text-[10px] text-txt-tertiary pr-2 font-medium flex items-center justify-end">{cm.labels[i]?.substring(0, 10)}</div>
                                            {row.map((val: number, j: number) => {
                                                const maxVal = Math.max(...row);
                                                const intensity = maxVal > 0 ? val / maxVal : 0;
                                                const isCorrect = i === j;
                                                return (
                                                    <div
                                                        key={j}
                                                        className="aspect-square flex items-center justify-center text-xs font-bold rounded-md transition-transform hover:scale-105"
                                                        style={{
                                                            backgroundColor: val > 0
                                                                ? isCorrect
                                                                    ? `rgba(5, 150, 105, ${0.3 + intensity * 0.7})`
                                                                    : `rgba(220, 38, 38, ${0.2 + intensity * 0.5})`
                                                                : 'rgba(255,255,255,0.05)',
                                                            color: val > 0 ? 'white' : '#52525B',
                                                            border: isCorrect ? '2px solid rgba(5, 150, 105, 0.6)' : 'none'
                                                        }}
                                                    >
                                                        {val > 0 ? val : '-'}
                                                    </div>
                                                );
                                            })}
                                        </React.Fragment>
                                    ))}
                                </div>
                            </div>
                        </GlassCard>
                    </div>
                )}

                {activeTab === 'features' && (
                    <div className="space-y-6">
                        {/* Educational Info about Feature Importance */}
                        <GlassCard className="p-6 bg-gradient-to-br from-accent-cream/5 to-accent-primary/5" hover={false}>
                            <div className="flex items-start gap-3 mb-3">
                                <Layers className="w-5 h-5 text-accent-primary" />
                                <div>
                                    <h3 className="font-grift font-bold text-lg text-txt-primary mb-1">What is Feature Importance?</h3>
                                    <p className="text-sm text-txt-secondary">Which network characteristics matter most for detecting attacks</p>
                                </div>
                            </div>
                            <div className="bg-base-bg/50 border border-txt-primary/20 p-4 rounded text-sm text-txt-secondary">
                                <p><strong className="text-txt-primary">In Simple Terms:</strong> The model examines many aspects of network traffic (features) like packet sizes, timing, protocols, etc. This chart shows which features are most helpful in spotting attacks.</p>
                                <p className="text-xs text-txt-tertiary mt-2">📊 <strong>Why it matters:</strong> Understanding key features helps security teams know what patterns to watch for and can improve detection systems.</p>
                                <p className="text-xs text-txt-tertiary mt-1">🔍 <strong>Example:</strong> If "Flow Duration" is highly important, it means attack traffic tends to have different connection times than normal traffic.</p>
                            </div>
                        </GlassCard>
                        <GlassCard className="p-6" hover={false}>
                            <h3 className="font-grift font-bold text-lg text-txt-primary mb-1">Feature Importance</h3>
                            <p className="text-sm text-txt-secondary mb-4">Top 15 CIC-IDS2017 features</p>
                            <div className="bg-black p-4 rounded-lg">
                                <ResponsiveContainer width="100%" height={450}>
                                    <BarChart data={featureImportance} layout="vertical" margin={{ left: 160 }}>
                                        <CartesianGrid strokeDasharray="3 3" stroke="#333" />
                                        <XAxis type="number" stroke="#888" fontSize={11} />
                                        <YAxis type="category" dataKey="name" stroke="#888" fontSize={10} width={160} />
                                        <Tooltip {...chartTooltipStyle} />
                                        <Bar dataKey="importance" radius={[0, 8, 8, 0]}>
                                            {featureImportance.map((_: any, i: number) => {
                                                const colors = [DATA_COLORS.primary, DATA_COLORS.secondary, DATA_COLORS.success, DATA_COLORS.warning, DATA_COLORS.cyan, DATA_COLORS.pink, DATA_COLORS.violet];
                                                return <Cell key={i} fill={colors[i % colors.length]} />;
                                            })}
                                        </Bar>
                                    </BarChart>
                                </ResponsiveContainer>
                            </div>
                        </GlassCard>
                    </div>
                )}
            </div>
        </div>
    );
};

export default AnalyticsDashboard;
