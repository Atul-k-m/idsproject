"use client";
import React, { useState } from 'react';
import axios from 'axios';
import { Globe, Loader2, Shield, AlertTriangle, ExternalLink } from 'lucide-react';
import { GlassCard, Button } from './ui';

const WebsiteChecker = () => {
    const [url, setUrl] = useState('');
    const [loading, setLoading] = useState(false);
    const [result, setResult] = useState<any>(null);
    const [error, setError] = useState<string | null>(null);

    const checkWebsite = async () => {
        if (!url.trim()) return;

        setLoading(true);
        setResult(null);
        setError(null);

        try {
            const res = await axios.post('http://localhost:5000/check-url', { url });
            if (res.data.status === 'success') {
                setResult(res.data);
            } else {
                setError(res.data.message || 'Analysis failed');
            }
        } catch (e: any) {
            setError(e.response?.data?.message || 'Connection error');
        }

        setLoading(false);
    };

    return (
        <GlassCard className="overflow-hidden" hover={false}>
            <div className="px-5 py-4 border-b border-white/10 flex items-center gap-3 bg-surface/40">
                <Globe className="w-5 h-5 text-blue-400" />
                <div>
                    <h3 className="font-grift font-semibold text-sm text-txt-primary">Website Checker</h3>
                    <p className="text-xs text-txt-disabled">Analyze URL security</p>
                </div>
            </div>

            <div className="p-5 space-y-4">
                {/* URL Input */}
                <div className="flex gap-2">
                    <input
                        type="url"
                        value={url}
                        onChange={(e) => setUrl(e.target.value)}
                        placeholder="https://example.com"
                        className="flex-1 bg-base-bg/50 border border-white/10 rounded-xl px-4 py-2.5 text-sm text-txt-primary placeholder-txt-tertiary focus:outline-none focus:border-accent-primary/50 focus:ring-2 focus:ring-accent-primary/20 transition-all"
                        onKeyDown={(e) => e.key === 'Enter' && checkWebsite()}
                    />
                    <Button variant="secondary" onClick={checkWebsite} disabled={loading || !url.trim()}>
                        {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <ExternalLink className="w-4 h-4" />}
                    </Button>
                </div>

                {/* Error */}
                {error && (
                    <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/30 text-sm text-red-400">
                        {error}
                    </div>
                )}

                {/* Result */}
                {result && (
                    <div className={`p-4 rounded-xl animate-scale-in ${result.is_safe ? 'bg-emerald-500/10 border border-emerald-500/30' : 'bg-red-500/10 border border-red-500/30'}`}>
                        <div className="flex items-center gap-3 mb-3">
                            {result.is_safe ? (
                                <Shield className="w-5 h-5 text-emerald-400" />
                            ) : (
                                <AlertTriangle className="w-5 h-5 text-red-400" />
                            )}
                            <span className="font-grift font-semibold text-txt-primary">
                                {result.is_safe ? 'Website Appears Safe' : 'Potential Threat Detected'}
                            </span>
                        </div>

                        {result.details && (
                            <div className="text-xs text-txt-secondary space-y-1">
                                {result.details.map((detail: string, i: number) => (
                                    <div key={i} className="flex items-center gap-2">
                                        <span className="w-1 h-1 rounded-full bg-current" />
                                        {detail}
                                    </div>
                                ))}
                            </div>
                        )}
                    </div>
                )}

                {!result && !error && !loading && (
                    <div className="text-center py-4 text-txt-disabled text-sm">
                        Enter a URL to analyze its security profile
                    </div>
                )}
            </div>
        </GlassCard>
    );
};

export default WebsiteChecker;
