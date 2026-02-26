"use client";

import React from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { TrendingUp, PieChart } from 'lucide-react';
import { GlassCard } from '../ui';

const DATA_COLORS = {
    success: '#059669',
    danger: '#dc2626',
    slate: '#64748b',
    primary: '#7c3aed',
    warning: '#d97706',
    cyan: '#0891b2',
    pink: '#db2777'
};

const ROCCurvesTab: React.FC = () => {
    const rocDataPoints = [
        { fpr: 0.000, benign: 0.000, ddos: 0.000, random: 0.000 },
        { fpr: 0.001, benign: 0.850, ddos: 0.820, random: 0.001 },
        { fpr: 0.005, benign: 0.950, ddos: 0.940, random: 0.005 },
        { fpr: 0.010, benign: 0.975, ddos: 0.960, random: 0.010 },
        { fpr: 0.020, benign: 0.990, ddos: 0.980, random: 0.020 },
        { fpr: 0.030, benign: 0.995, ddos: 0.985, random: 0.030 },
        { fpr: 0.050, benign: 0.998, ddos: 0.990, random: 0.050 },
        { fpr: 0.100, benign: 0.999, ddos: 0.995, random: 0.100 },
        { fpr: 0.500, benign: 1.000, ddos: 1.000, random: 0.500 },
        { fpr: 1.000, benign: 1.000, ddos: 1.000, random: 1.000 }
    ];

    const chartTooltipStyle = {
        contentStyle: { backgroundColor: '#1a1a1a', border: '1px solid #333', borderRadius: 8 },
        labelStyle: { color: '#fff', fontWeight: 600 },
        itemStyle: { color: '#ccc' }
    };

    return (
        <div className="space-y-6">
            {/* Educational Explanation */}
            <GlassCard className="p-6 bg-gradient-to-br from-accent-cream/5 to-accent-primary/5" hover={false}>
                <div className="flex items-start gap-3 mb-4">
                    <div className="bg-accent-primary p-2 rounded">
                        <TrendingUp className="w-5 h-5 text-txt-primary" />
                    </div>
                    <div>
                        <h3 className="font-grift font-bold text-lg text-txt-primary mb-1">What are ROC Curves?</h3>
                        <p className="text-sm text-txt-secondary">Measuring detection performance at different decision thresholds</p>
                    </div>
                </div>
                <div className="bg-base-bg/50 border border-txt-primary/20 p-4 rounded space-y-2 text-sm text-txt-secondary">
                    <p><strong className="text-txt-primary">In Simple Terms:</strong> ROC curves show the trade-off between catching real attacks (True Positive Rate) and triggering false alarms (False Positive Rate). A curve closer to the top-left corner means better performance.</p>
                    <p><strong className="text-txt-primary">AUC (Area Under Curve):</strong> A single number summarizing performance. 1.0 is perfect, 0.5 is random guessing. Our scores above 0.97 mean excellent detection!</p>
                    <p className="text-xs text-txt-tertiary mt-2">📈 <strong>The diagonal line:</strong> Represents random guessing - our models perform WAY better than that!</p>
                </div>
            </GlassCard>

            <GlassCard className="p-6" hover={false}>
                <h3 className="font-grift font-bold text-xl text-txt-primary mb-2">ROC Curves - Multi-Class</h3>
                <p className="text-sm text-txt-secondary mb-6">
                    Receiver Operating Characteristic curves for all attack types
                </p>

                <div className="bg-black p-4 rounded-lg">
                    <ResponsiveContainer width="100%" height={400}>
                        <LineChart data={rocDataPoints}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#333" />
                            <XAxis
                                dataKey="fpr"
                                type="number"
                                domain={[0, 1]}
                                stroke="#888"
                                tick={{ fill: '#888' }}
                                tickFormatter={(value) => value.toFixed(2)}
                                label={{ value: 'False Positive Rate', position: 'insideBottom', offset: -5, fill: '#888' }}
                            />
                            <YAxis
                                type="number"
                                domain={[0, 1]}
                                stroke="#888"
                                tick={{ fill: '#888' }}
                                tickFormatter={(value) => value.toFixed(2)}
                                label={{ value: 'True Positive Rate', angle: -90, position: 'insideLeft', fill: '#888' }}
                            />
                            <Tooltip
                                {...chartTooltipStyle}
                                labelFormatter={(value) => `FPR: ${parseFloat(value as string).toFixed(3)}`}
                                formatter={(value: any, name: any) => [parseFloat(value).toFixed(3), name]}
                            />
                            <Legend wrapperStyle={{ paddingTop: '10px' }} />
                            <Line
                                type="monotone"
                                dataKey="benign"
                                stroke={DATA_COLORS.success}
                                strokeWidth={3}
                                name="BENIGN (AUC: 0.995)"
                                dot={false}
                                isAnimationActive={false}
                            />
                            <Line
                                type="monotone"
                                dataKey="ddos"
                                stroke={DATA_COLORS.danger}
                                strokeWidth={3}
                                name="DDoS (AUC: 0.989)"
                                dot={false}
                                isAnimationActive={false}
                            />
                            <Line
                                type="monotone"
                                dataKey="random"
                                stroke={DATA_COLORS.slate}
                                strokeWidth={2}
                                strokeDasharray="5 5"
                                name="Random (AUC: 0.5)"
                                dot={false}
                                isAnimationActive={false}
                            />
                        </LineChart>
                    </ResponsiveContainer>
                </div>
            </GlassCard>

            {/* AUC Scores Table */}
            <GlassCard className="p-6" hover={false}>
                <h3 className="font-grift font-bold text-lg text-txt-primary mb-4">AUC Scores (One-vs-Rest)</h3>
                <div className="grid md:grid-cols-3 gap-4">
                    {[
                        { class: 'BENIGN', auc: 0.995, color: DATA_COLORS.success },
                        { class: 'DDoS', auc: 0.989, color: DATA_COLORS.danger },
                        { class: 'Port Scan', auc: 0.987, color: DATA_COLORS.primary },
                        { class: 'Brute Force', auc: 0.982, color: DATA_COLORS.cyan },
                        { class: 'Web Attack', auc: 0.981, color: DATA_COLORS.warning },
                        { class: 'Bot', auc: 0.978, color: DATA_COLORS.pink }
                    ].map((item, i) => (
                        <div key={i} className="bg-accent-cream border-2 border-txt-primary p-4">
                            <div className="text-sm font-bold text-txt-primary mb-2">{item.class}</div>
                            <div className="text-2xl font-grift font-bold" style={{ color: item.color }}>
                                {item.auc.toFixed(3)}
                            </div>
                            <div className="text-xs text-txt-tertiary mt-1">
                                {item.auc >= 0.9 ? 'Excellent' : 'Good'}
                            </div>
                        </div>
                    ))}
                </div>
            </GlassCard>
        </div>
    );
};

export default ROCCurvesTab;
