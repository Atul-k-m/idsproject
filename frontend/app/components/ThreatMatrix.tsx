"use client";
import React from 'react';
import { Grid3X3, AlertTriangle, Shield, Activity } from 'lucide-react';

/* 
  THREAT MATRIX - Visual Threat Categorization
  Sentinel Aurora Design System
*/

interface ThreatMatrixProps {
    data?: {
        categories: string[];
        values: number[];
    };
}

const ThreatMatrix: React.FC<ThreatMatrixProps> = ({ data }) => {
    // Default data if none provided
    const categories = data?.categories || [
        'DDoS', 'Port Scan', 'SQL Injection', 'XSS',
        'Brute Force', 'Bot', 'Web Attack', 'Infiltration'
    ];

    const values = data?.values || [45, 23, 12, 8, 18, 32, 15, 7];

    const maxValue = Math.max(...values);

    const getColor = (value: number) => {
        const ratio = value / maxValue;
        if (ratio > 0.7) return 'var(--status-error)';
        if (ratio > 0.4) return 'var(--deep-peach)';
        if (ratio > 0.2) return 'var(--status-warning)';
        return 'var(--status-success)';
    };

    return (
        <div className="glass-card overflow-hidden">
            <div className="px-5 py-4 border-b border-[var(--border-subtle)] flex items-center gap-3"
                style={{ background: 'var(--bg-surface)' }}>
                <Grid3X3 size={18} style={{ color: 'var(--peach-100)' }} />
                <h3 className="font-display font-semibold text-sm">Threat Distribution</h3>
            </div>

            <div className="p-5">
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                    {categories.map((cat, i) => {
                        const value = values[i] || 0;
                        const color = getColor(value);

                        return (
                            <div
                                key={cat}
                                className="p-3 rounded-lg text-center transition-transform hover:scale-105"
                                style={{
                                    background: 'var(--bg-surface)',
                                    border: '1px solid var(--border-subtle)'
                                }}
                            >
                                <div
                                    className="text-2xl font-display font-bold mb-1"
                                    style={{ color }}
                                >
                                    {value}
                                </div>
                                <div className="text-[10px] text-[var(--text-tertiary)] uppercase tracking-wider truncate">
                                    {cat}
                                </div>
                            </div>
                        );
                    })}
                </div>
            </div>
        </div>
    );
};

export default ThreatMatrix;
