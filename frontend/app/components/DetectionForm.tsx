"use client";
import React, { useState } from 'react';
import { FileText, Send, Loader2 } from 'lucide-react';

/* 
  DETECTION FORM - Manual Feature Input
  Sentinel Aurora Design System
*/

interface DetectionFormProps {
    onSubmit: (features: number[]) => void;
    loading?: boolean;
}

const DetectionForm: React.FC<DetectionFormProps> = ({ onSubmit, loading = false }) => {
    const [input, setInput] = useState('');

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        if (!input.trim()) return;

        const features = input
            .split(',')
            .map(v => parseFloat(v.trim()))
            .filter(v => !isNaN(v));

        if (features.length > 0) {
            onSubmit(features);
        }
    };

    return (
        <div className="glass-card overflow-hidden">
            <div className="px-5 py-4 border-b border-[var(--border-subtle)] flex items-center gap-3"
                style={{ background: 'var(--bg-surface)' }}>
                <FileText size={18} style={{ color: 'var(--sage)' }} />
                <h3 className="font-display font-semibold text-sm">Manual Detection</h3>
            </div>

            <form onSubmit={handleSubmit} className="p-5 space-y-4">
                <div>
                    <label className="text-caption block mb-2">FEATURE VECTOR</label>
                    <textarea
                        value={input}
                        onChange={(e) => setInput(e.target.value)}
                        placeholder="Enter comma-separated feature values (e.g., 0.5, 1.2, 0.8, ...)"
                        className="input input-mono"
                        style={{ minHeight: '100px' }}
                    />
                </div>

                <button
                    type="submit"
                    disabled={loading || !input.trim()}
                    className="btn btn-primary w-full"
                >
                    {loading ? (
                        <>
                            <Loader2 size={16} className="animate-spin" />
                            Analyzing...
                        </>
                    ) : (
                        <>
                            <Send size={16} />
                            Run Detection
                        </>
                    )}
                </button>
            </form>
        </div>
    );
};

export default DetectionForm;
