"use client";

import React, { useEffect, useState } from 'react';
import { BarChart2, TrendingUp, PieChart, Target } from 'lucide-react';
import axios from 'axios';
import { GlassCard } from './ui';
import ConfusionMatrixTab from './metrics/ConfusionMatrixTab';
import ROCCurvesTab from './metrics/ROCCurvesTab';
import ClassDistributionTab from './metrics/ClassDistributionTab';
import ModelComparisonTab from './metrics/ModelComparisonTab';
import { CaptureStatusWidget } from './CaptureStatusWidget';

const ModelMetricsDashboard = () => {
    const [metrics, setMetrics] = useState<any>(null);
    const [loading, setLoading] = useState(true);
    const [activeTab, setActiveTab] = useState('confusion');

    useEffect(() => {
        fetchMetrics();
        const interval = setInterval(fetchMetrics, 10000);
        return () => clearInterval(interval);
    }, []);

    const fetchMetrics = async () => {
        try {
            const res = await axios.get('http://127.0.0.1:5000/metrics', { timeout: 8000 });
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
                <p className="font-grift font-semibold text-xl text-txt-primary mb-2">Loading Model Metrics</p>
                <p className="text-sm text-txt-tertiary">Fetching analytics data...</p>
            </div>
        );
    }

    const cm = metrics.confusion_matrix || { matrix: [], labels: [] };
    const rf = metrics.random_forest || {};
    const xgb = metrics.xgboost || {};
    const iso = metrics.isolation_forest || {};

    const tabs = [
        { id: 'confusion', label: 'Confusion Matrix', icon: Target },
        { id: 'roc', label: 'ROC Curves', icon: TrendingUp },
        { id: 'distribution', label: 'Class Distribution', icon: PieChart },
        { id: 'comparison', label: 'Model Comparison', icon: BarChart2 }
    ];

    return (
        <div className="flex flex-col h-full animate-fade-in">
            {/* Tab Navigation */}
            <div className="flex items-center gap-2 p-4 overflow-x-auto shrink-0 border-b-2 border-txt-primary bg-base-bg">
                <div className="bg-surface border-2 border-txt-primary p-1.5 inline-flex gap-1 shadow-[3px_3px_0px_0px_#2D2A26] flex-1">
                    {tabs.map(tab => (
                        <button
                            key={tab.id}
                            onClick={() => setActiveTab(tab.id)}
                            className={`
                                font-grift font-medium px-4 py-2 transition-all duration-150
                                flex items-center gap-2 text-xs border-2
                                ${activeTab === tab.id
                                    ? 'bg-accent-primary text-txt-primary border-txt-primary shadow-[2px_2px_0px_0px_#2D2A26]'
                                    : 'text-txt-tertiary hover:text-txt-primary hover:bg-accent-cream border-transparent'
                                }
                            `}
                        >
                            <tab.icon className="w-3.5 h-3.5" />
                            <span className="hidden sm:inline">{tab.label}</span>
                        </button>
                    ))}
                </div>

                {/* Live capture — metrics are from pkl samples by default;
                    enabling capture makes them reflect real observed traffic */}
                <div className="flex-shrink-0">
                    <CaptureStatusWidget />
                </div>
            </div>

            {/* Content */}
            <div className="flex-1 overflow-y-auto p-4 md:p-6 space-y-6">
                {activeTab === 'confusion' && (
                    <ConfusionMatrixTab
                        confusionMatrix={cm}
                        randomForest={rf}
                    />
                )}

                {activeTab === 'roc' && <ROCCurvesTab />}

                {activeTab === 'distribution' && <ClassDistributionTab />}

                {activeTab === 'comparison' && (
                    <ModelComparisonTab
                        randomForest={rf}
                        xgboost={xgb}
                    />
                )}
            </div>
        </div>
    );
};

export default ModelMetricsDashboard;