"use client";
import React from 'react';
import { Activity, Database, Shield, Zap, TrendingUp, AlertTriangle } from 'lucide-react';
import { GlassCard } from './ui';

interface MetricCardProps {
  metrics: any;
}

const MetricCard: React.FC<MetricCardProps> = ({ metrics }) => {
  if (!metrics) {
    return (
      <GlassCard className="p-6 text-center" hover={false}>
        <Activity className="w-8 h-8 mx-auto mb-3 text-txt-disabled" />
        <p className="text-sm text-txt-secondary">Loading model metrics...</p>
      </GlassCard>
    );
  }

  const rf = metrics.random_forest || {};
  const summary = metrics.summary || {};
  const iso = metrics.isolation_forest || {};

  const stats = [
    { label: 'Accuracy', value: `${(rf.accuracy * 100).toFixed(1)}%`, icon: Shield, color: 'text-emerald-400' },
    { label: 'F1-Score', value: `${(rf.f1_score * 100).toFixed(1)}%`, icon: Zap, color: 'text-accent-primary' },
    { label: 'Precision', value: `${(rf.precision * 100).toFixed(1)}%`, icon: TrendingUp, color: 'text-blue-400' },
    { label: 'Training Samples', value: summary.train_samples?.toLocaleString() || 'N/A', icon: Database, color: 'text-accent-sage' },
    { label: 'Attack Classes', value: summary.classes || 'N/A', icon: AlertTriangle, color: 'text-accent-coral' },
    { label: 'Anomalies', value: iso.outlier_count || 0, icon: Activity, color: 'text-red-400' },
  ];

  return (
    <GlassCard className="overflow-hidden" hover={false}>
      <div className="px-5 py-4 border-b border-white/10 flex items-center gap-3 bg-surface/40">
        <Activity className="w-5 h-5 text-accent-primary" />
        <h3 className="font-grift font-semibold text-sm text-txt-primary">Model Performance</h3>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-3 gap-px bg-white/5">
        {stats.map((stat, i) => {
          const Icon = stat.icon;
          return (
            <div key={stat.label} className="p-4 bg-surface/60 hover:bg-surface-hover transition-colors">
              <div className="flex items-center gap-2 mb-2">
                <Icon className="w-3.5 h-3.5 text-txt-tertiary" />
                <span className="text-[10px] uppercase tracking-wider text-txt-tertiary font-medium">{stat.label}</span>
              </div>
              <div className={`text-xl font-grift font-bold ${stat.color}`}>{stat.value}</div>
            </div>
          );
        })}
      </div>
    </GlassCard>
  );
};

export default MetricCard;
