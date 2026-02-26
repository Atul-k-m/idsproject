"use client";

import React from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { PieChart } from 'lucide-react';
import { GlassCard } from '../ui';

const DATA_COLORS = {
    danger: '#dc2626',
    success: '#059669'
};

const ClassDistributionTab: React.FC = () => {
    const classDistData = [
        { class: 'BENIGN', before: 80.0, after: 25.0 },
        { class: 'DDoS', before: 10.0, after: 25.0 },
        { class: 'Port Scan', before: 2.5, after: 25.0 },
        { class: 'Brute Force', before: 3.0, after: 25.0 },
        { class: 'Web Attack', before: 2.0, after: 25.0 },
        { class: 'Bot', before: 1.5, after: 25.0 }
    ];

    const chartTooltipStyle = {
        contentStyle: { backgroundColor: '#1a1a1a', border: '1px solid #333', borderRadius: 8 },
        labelStyle: { color: '#fff', fontWeight: 600 },
        itemStyle: { color: '#ccc' }
    };

    return (
        <div className="space-y-6">
            {/* Educational Explanation */}
            <GlassCard className="p-6 bg-gradient-to-br from-accent-cream/5 to-accent-sage/5" hover={false}>
                <div className="flex items-start gap-3 mb-4">
                    <div className="bg-accent-sage p-2 rounded">
                        <PieChart className="w-5 h-5 text-txt-primary" />
                    </div>
                    <div>
                        <h3 className="font-grift font-bold text-lg text-txt-primary mb-1">What is SMOTE?</h3>
                        <p className="text-sm text-txt-secondary">Fixing Imbalanced Training Data for Better Detection</p>
                    </div>
                </div>
                <div className="bg-base-bg/50 border border-txt-primary/20 p-4 rounded space-y-2 text-sm text-txt-secondary">
                    <p><strong className="text-txt-primary">The Problem:</strong> Real network traffic is mostly BENIGN (80%+). If we train on this imbalanced data, the AI learns to just guess "benign" for everything!</p>
                    <p><strong className="text-txt-primary">SMOTE Solution:</strong> Synthetic Minority Over-sampling Technique creates artificial attack examples to balance the dataset. Now each attack type gets equal representation during training.</p>
                    <p className="text-xs text-txt-tertiary mt-2">⚖️ <strong>Result:</strong> The AI learns to detect ALL attack types effectively, not just the common ones!</p>
                </div>
            </GlassCard>

            <GlassCard className="p-6" hover={false}>
                <h3 className="font-grift font-bold text-xl text-txt-primary mb-2">Class Distribution - SMOTE Impact</h3>
                <p className="text-sm text-txt-secondary mb-6">
                    Dataset balancing using Synthetic Minority Over-sampling Technique
                </p>

                <div className="bg-black p-4 rounded-lg mb-6">
                    <ResponsiveContainer width="100%" height={400}>
                        <BarChart data={classDistData}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#333" />
                            <XAxis dataKey="class" stroke="#888" angle={-15} textAnchor="end" height={100} fontSize={11} />
                            <YAxis stroke="#888" label={{ value: 'Percentage (%)', angle: -90, position: 'insideLeft', fill: '#888' }} />
                            <Tooltip {...chartTooltipStyle} />
                            <Legend />
                            <Bar dataKey="before" fill={DATA_COLORS.danger} name="Before SMOTE" />
                            <Bar dataKey="after" fill={DATA_COLORS.success} name="After SMOTE" />
                        </BarChart>
                    </ResponsiveContainer>
                </div>

                <div className="grid md:grid-cols-2 gap-6">
                    <div className="bg-accent-cream border-2 border-txt-primary p-5">
                        <h4 className="font-bold text-txt-primary mb-3">Before SMOTE</h4>
                        <div className="space-y-2 text-sm">
                            <div className="flex justify-between">
                                <span className="text-txt-secondary">BENIGN:</span>
                                <span className="font-bold text-txt-primary">80.0%</span>
                            </div>
                            <div className="flex justify-between">
                                <span className="text-txt-secondary">Attack Classes:</span>
                                <span className="font-bold text-txt-primary">20.0%</span>
                            </div>
                            <div className="flex justify-between">
                                <span className="text-txt-secondary">Total Samples:</span>
                                <span className="font-bold text-txt-primary">~19,950</span>
                            </div>
                            <div className="text-xs text-txt-tertiary mt-3">
                                ⚠️ Severe class imbalance - model bias towards majority class
                            </div>
                        </div>
                    </div>

                    <div className="bg-accent-cream border-2 border-txt-primary p-5">
                        <h4 className="font-bold text-txt-primary mb-3">After SMOTE</h4>
                        <div className="space-y-2 text-sm">
                            <div className="flex justify-between">
                                <span className="text-txt-secondary">All Classes:</span>
                                <span className="font-bold text-txt-primary">~25.0% each</span>
                            </div>
                            <div className="flex justify-between">
                                <span className="text-txt-secondary">Balanced:</span>
                                <span className="font-bold text-accent-success">Yes ✓</span>
                            </div>
                            <div className="flex justify-between">
                                <span className="text-txt-secondary">Total Samples:</span>
                                <span className="font-bold text-txt-primary">~255,360</span>
                            </div>
                            <div className="text-xs text-txt-tertiary mt-3">
                                ✓ Balanced representation - improved minority attack detection
                            </div>
                        </div>
                    </div>
                </div>
            </GlassCard>
        </div>
    );
};

export default ClassDistributionTab;
