"use client";

import React from 'react';
import { Target } from 'lucide-react';
import { GlassCard } from '../ui';

interface ConfusionMatrixTabProps {
    confusionMatrix: {
        matrix: number[][];
        labels: string[];
    };
    randomForest: {
        accuracy: number;
    };
}

const ConfusionMatrixTab: React.FC<ConfusionMatrixTabProps> = ({ confusionMatrix, randomForest }) => {
    const cm = confusionMatrix;

    return (
        <div className="space-y-6">
            {/* Educational Explanation */}
            <GlassCard className="p-6 bg-gradient-to-br from-accent-cream/5 to-accent-coral/5" hover={false}>
                <div className="flex items-start gap-3 mb-4">
                    <div className="bg-accent-coral p-2 rounded">
                        <Target className="w-5 h-5 text-txt-primary" />
                    </div>
                    <div>
                        <h3 className="font-grift font-bold text-lg text-txt-primary mb-1">What is a Confusion Matrix?</h3>
                        <p className="text-sm text-txt-secondary">A detailed breakdown of correct vs incorrect predictions</p>
                    </div>
                </div>
                <div className="bg-base-bg/50 border border-txt-primary/20 p-4 rounded space-y-2 text-sm text-txt-secondary">
                    <p><strong className="text-txt-primary">How to Read It:</strong> Each cell shows how many times the model predicted one class (column) when the actual class was another (row).</p>
                    <div className="grid md:grid-cols-2 gap-3 text-xs mt-2">
                        <div className="flex items-start gap-2">
                            <div className="w-4 h-4 rounded" style={{ backgroundColor: 'rgba(5, 150, 105, 0.6)' }}></div>
                            <div><strong className="text-txt-primary">Green cells (diagonal):</strong> Correct predictions! Model identified the attack type properly.</div>
                        </div>
                        <div className="flex items-start gap-2">
                            <div className="w-4 h-4 rounded" style={{ backgroundColor: 'rgba(220, 38, 38, 0.6)' }}></div>
                            <div><strong className="text-txt-primary">Red cells (off-diagonal):</strong> Mistakes. Model confused one attack type for another.</div>
                        </div>
                    </div>
                    <p className="text-xs text-txt-tertiary mt-2">💡 <strong>Ideal Matrix:</strong> Bright green diagonal with minimal red elsewhere = excellent accuracy!</p>
                </div>
            </GlassCard>

            <GlassCard className="p-6" hover={false}>
                <h3 className="font-grift font-bold text-xl text-txt-primary mb-2">Confusion Matrix Heatmap</h3>
                <p className="text-sm text-txt-secondary mb-6">
                    AA-RF Model Performance - {cm.labels?.length || 0} Attack Classes
                </p>

                {cm.matrix && cm.matrix.length > 0 ? (
                    <div className="overflow-x-auto">
                        <div className="min-w-[800px] grid gap-1" style={{
                            gridTemplateColumns: `120px repeat(${cm.labels.length}, 1fr)`
                        }}>
                            {/* Header row */}
                            <div className="text-xs font-bold text-txt-tertiary p-2"></div>
                            {cm.labels.map((label: string, i: number) => (
                                <div key={i} className="text-[9px] font-bold text-txt-tertiary p-2 text-center transform -rotate-45 origin-bottom-left">
                                    {label.substring(0, 12)}
                                </div>
                            ))}

                            {/* Matrix rows */}
                            {cm.matrix.map((row: number[], actualIdx: number) => (
                                <React.Fragment key={actualIdx}>
                                    <div className="text-xs font-bold text-txt-primary p-2 flex items-center">
                                        {cm.labels[actualIdx]?.substring(0, 15)}
                                    </div>
                                    {row.map((value: number, predIdx: number) => {
                                        const rowSum = row.reduce((a, b) => a + b, 0);
                                        const intensity = rowSum > 0 ? value / rowSum : 0;
                                        const isCorrect = actualIdx === predIdx;

                                        return (
                                            <div
                                                key={predIdx}
                                                className="border border-txt-disabled p-2 text-center text-xs font-bold flex items-center justify-center"
                                                style={{
                                                    backgroundColor: isCorrect
                                                        ? `rgba(5, 150, 105, ${0.2 + intensity * 0.8})`
                                                        : `rgba(220, 38, 38, ${intensity * 0.6})`,
                                                    color: intensity > 0.5 ? '#fff' : '#2D2A26'
                                                }}
                                                title={`Actual: ${cm.labels[actualIdx]}, Predicted: ${cm.labels[predIdx]}, Count: ${value}`}
                                            >
                                                {value}
                                            </div>
                                        );
                                    })}
                                </React.Fragment>
                            ))}
                        </div>
                    </div>
                ) : (
                    <div className="text-center text-txt-tertiary py-12">
                        No confusion matrix data available
                    </div>
                )}
            </GlassCard>

            {/* Summary Stats */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <GlassCard className="p-5">
                    <div className="text-xs font-bold text-txt-tertiary uppercase mb-2">Overall Accuracy</div>
                    <div className="text-3xl font-grift font-bold text-accent-primary">
                        {((randomForest.accuracy || 0) * 100).toFixed(2)}%
                    </div>
                </GlassCard>
                <GlassCard className="p-5">
                    <div className="text-xs font-bold text-txt-tertiary uppercase mb-2">Total Classes</div>
                    <div className="text-3xl font-grift font-bold text-accent-coral">
                        {cm.labels?.length || 0}
                    </div>
                </GlassCard>
                <GlassCard className="p-5">
                    <div className="text-xs font-bold text-txt-tertiary uppercase mb-2">True Positives</div>
                    <div className="text-3xl font-grift font-bold text-accent-sage">
                        {cm.matrix ? cm.matrix.reduce((sum: number, row: number[], i: number) => sum + row[i], 0) : 0}
                    </div>
                </GlassCard>
                <GlassCard className="p-5">
                    <div className="text-xs font-bold text-txt-tertiary uppercase mb-2">Misclassifications</div>
                    <div className="text-3xl font-grift font-bold text-txt-secondary">
                        {cm.matrix ? cm.matrix.reduce((sum: number, row: number[], i: number) =>
                            sum + row.reduce((rowSum: number, val: number, j: number) =>
                                rowSum + (i !== j ? val : 0), 0), 0) : 0}
                    </div>
                </GlassCard>
            </div>
        </div>
    );
};

export default ConfusionMatrixTab;
