"use client";
import React, { useState } from 'react';
import axios from 'axios';
import { Layers, Play, Loader2, CheckCircle, XCircle } from 'lucide-react';

/* 
  BATCH TESTER - Multiple Sample Testing
  Sentinel Aurora Design System
*/

const BatchTester = () => {
    const [samples, setSamples] = useState<string>('');
    const [loading, setLoading] = useState(false);
    const [results, setResults] = useState<any[]>([]);

    const runBatch = async () => {
        if (!samples.trim()) return;

        setLoading(true);
        setResults([]);

        try {
            const lines = samples.trim().split('\n');
            const batch = lines.map(line => ({
                features: line.split(',').map(v => parseFloat(v.trim()))
            }));

            const res = await axios.post('http://localhost:5000/batch-predict', { batch });
            if (res.data.status === 'success') {
                setResults(res.data.results);
            }
        } catch (e) {
            console.error('Batch error:', e);
        }

        setLoading(false);
    };

    return (
        <div className="glass-card overflow-hidden">
            <div className="px-5 py-4 border-b border-[var(--border-subtle)] flex items-center justify-between"
                style={{ background: 'var(--bg-surface)' }}>
                <div className="flex items-center gap-3">
                    <Layers size={18} style={{ color: 'var(--deep-peach)' }} />
                    <h3 className="font-display font-semibold text-sm">Batch Tester</h3>
                </div>
                <span className="badge badge-neutral text-[10px]">
                    {samples.split('\n').filter(l => l.trim()).length} samples
                </span>
            </div>

            <div className="p-5 space-y-4">
                <div>
                    <label className="text-caption block mb-2">SAMPLE DATA</label>
                    <textarea
                        value={samples}
                        onChange={(e) => setSamples(e.target.value)}
                        placeholder="Enter one feature vector per line&#10;0.5, 1.2, 0.8, ...&#10;0.3, 0.9, 1.1, ..."
                        className="input input-mono"
                        style={{ minHeight: '120px' }}
                    />
                </div>

                <button
                    onClick={runBatch}
                    disabled={loading || !samples.trim()}
                    className="btn btn-primary w-full"
                >
                    {loading ? (
                        <>
                            <Loader2 size={16} className="animate-spin" />
                            Processing Batch...
                        </>
                    ) : (
                        <>
                            <Play size={16} />
                            Run Batch Test
                        </>
                    )}
                </button>

                {/* Results */}
                {results.length > 0 && (
                    <div className="space-y-2 max-h-[200px] overflow-y-auto">
                        {results.map((r, i) => (
                            <div
                                key={i}
                                className="flex items-center justify-between p-3 rounded-lg animate-fadeIn"
                                style={{
                                    background: 'var(--bg-surface)',
                                    animationDelay: `${i * 50}ms`
                                }}
                            >
                                <div className="flex items-center gap-2">
                                    {r.prediction?.risk_level === 'Low' ? (
                                        <CheckCircle size={14} style={{ color: 'var(--status-success)' }} />
                                    ) : (
                                        <XCircle size={14} style={{ color: 'var(--status-error)' }} />
                                    )}
                                    <span className="text-sm font-mono">Sample {i + 1}</span>
                                </div>
                                <div className="text-right">
                                    <span
                                        className="text-sm font-medium"
                                        style={{
                                            color: r.prediction?.risk_level === 'Low'
                                                ? 'var(--status-success)'
                                                : 'var(--status-error)'
                                        }}
                                    >
                                        {r.prediction?.rf_prediction || 'Unknown'}
                                    </span>
                                </div>
                            </div>
                        ))}
                    </div>
                )}
            </div>
        </div>
    );
};

export default BatchTester;
