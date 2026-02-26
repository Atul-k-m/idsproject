"use client";
import React, { useState } from 'react';
import { Sliders, Zap, RotateCcw } from 'lucide-react';
import { GlassCard, Button } from './ui';

interface TrafficBuilderProps {
    onPredict: (features: number[]) => void;
}

const FEATURE_SLIDERS = [
    { name: 'Flow Duration', min: 0, max: 10000, default: 1000, unit: 'ms' },
    { name: 'Fwd Packets', min: 0, max: 1000, default: 50, unit: 'pkts' },
    { name: 'Bwd Packets', min: 0, max: 1000, default: 30, unit: 'pkts' },
    { name: 'Packet Length', min: 0, max: 1500, default: 500, unit: 'bytes' },
    { name: 'Flow Bytes/s', min: 0, max: 100000, default: 5000, unit: 'B/s' },
    { name: 'Flag Count', min: 0, max: 100, default: 10, unit: 'flags' },
];

const TrafficBuilder: React.FC<TrafficBuilderProps> = ({ onPredict }) => {
    const [values, setValues] = useState<number[]>(FEATURE_SLIDERS.map(s => s.default));

    const updateValue = (index: number, value: number) => {
        const newValues = [...values];
        newValues[index] = value;
        setValues(newValues);
    };

    const resetValues = () => {
        setValues(FEATURE_SLIDERS.map(s => s.default));
    };

    const handleSubmit = () => {
        const features = [...values];
        while (features.length < 78) features.push(0);
        onPredict(features);
    };

    return (
        <GlassCard className="overflow-hidden" hover={false}>
            <div className="px-5 py-4 border-b border-white/10 flex items-center justify-between bg-surface/40">
                <div className="flex items-center gap-3">
                    <Sliders className="w-5 h-5 text-accent-coral" />
                    <div>
                        <h3 className="font-grift font-semibold text-sm text-txt-primary">Traffic Builder</h3>
                        <p className="text-xs text-txt-disabled">Customize feature vectors</p>
                    </div>
                </div>
                <button onClick={resetValues} className="p-2 rounded-lg hover:bg-white/5 text-txt-tertiary hover:text-txt-primary transition-colors">
                    <RotateCcw className="w-4 h-4" />
                </button>
            </div>

            <div className="p-5 space-y-4">
                {FEATURE_SLIDERS.map((slider, i) => {
                    const percent = ((values[i] - slider.min) / (slider.max - slider.min)) * 100;
                    return (
                        <div key={slider.name} className="space-y-2">
                            <div className="flex justify-between text-xs">
                                <span className="text-txt-secondary">{slider.name}</span>
                                <span className="font-mono text-accent-primary">{values[i].toLocaleString()} {slider.unit}</span>
                            </div>
                            <input
                                type="range"
                                min={slider.min}
                                max={slider.max}
                                value={values[i]}
                                onChange={(e) => updateValue(i, parseInt(e.target.value))}
                                className="w-full h-1.5 rounded-full appearance-none cursor-pointer bg-surface"
                                style={{
                                    background: `linear-gradient(to right, #FEC89A 0%, #FEC89A ${percent}%, #25252F ${percent}%, #25252F 100%)`
                                }}
                            />
                        </div>
                    );
                })}

                <Button variant="primary" className="w-full mt-4" onClick={handleSubmit}>
                    <Zap className="w-4 h-4" />
                    Analyze Traffic
                </Button>
            </div>
        </GlassCard>
    );
};

export default TrafficBuilder;
