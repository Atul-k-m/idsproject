"use client";
import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Shield, Target, Beaker, Activity, BarChart3, Wifi, Network, Home as HomeIcon } from 'lucide-react';
import { grift } from './fonts';

import CyberRange from './components/CyberRange';
import EnhancedAnalyticsDashboard from './components/EnhancedAnalyticsDashboard';
import ModelMetricsDashboard from './components/ModelMetricsDashboard';
import ExpandedTestSuite from './components/ExpandedTestSuite';
import AttackSimulator from './components/AttackSimulator';
import MetricCard from './components/MetricCard';
import TrafficBuilder from './components/TrafficBuilder';
import WebsiteChecker from './components/WebsiteChecker';
import QuickTestButtons from './components/QuickTestButtons';
import HomePage from './components/Home';
import ManualTestPage from './components/ManualTestPage';
import NetworkLab from './components/NetworkLab';

// Types
type ViewMode = 'home' | 'cyber-range' | 'network-lab' | 'manual' | 'suite' | 'analytics' | 'metrics';

const tabs = [
  { id: 'home' as ViewMode, name: 'Home', icon: HomeIcon },
  { id: 'cyber-range' as ViewMode, name: 'Cyber Range', icon: Target },
  { id: 'network-lab' as ViewMode, name: 'Network Lab', icon: Network },
  { id: 'manual' as ViewMode, name: 'Manual Test', icon: Beaker },
  { id: 'suite' as ViewMode, name: 'Validation', icon: Activity },
  { id: 'analytics' as ViewMode, name: 'Research Analytics', icon: BarChart3 },
  { id: 'metrics' as ViewMode, name: 'Model Metrics', icon: Shield },
];

export default function Home() {
  const [viewMode, setViewMode] = useState<ViewMode>('home');
  const [metrics, setMetrics] = useState<any>(null);
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [featuresInput, setFeaturesInput] = useState('');
  const [isOnline, setIsOnline] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  useEffect(() => {
    axios.get('http://localhost:5000/metrics').then(res => {
      if (res.data.status === 'success') {
        setMetrics(res.data.metrics);
        setIsOnline(true);
      }
    }).catch(() => setIsOnline(false));
  }, []);

  const handlePredict = async (features: number[]) => {
    setLoading(true);
    setResult(null);
    try {
      const res = await axios.post('http://localhost:5000/predict', { features });
      if (res.data.status === 'success') setResult(res.data.prediction);
    } catch { }
    setLoading(false);
  };

  return (
    <div className={`${grift.variable} min-h-screen bg-gradient-to-br from-base-bg via-base-bg to-surface`}>

      {/* Top Command Bar */}
      <header className="sticky top-0 z-[100] border-b-2 border-txt-primary shadow-[0_4px_0px_0px_#2D2A26]" style={{ backgroundColor: '#ECE4DB' }}>
        <div className="max-w-[1920px] mx-auto px-4 md:px-6 py-4 flex items-center justify-between">

          {/* Logo */}
          <div className="flex items-center gap-3">
            <img
              src="/logo.png"
              alt="Sentinel IDS"
              className="h-10 w-auto"
            />
            <div className="hidden sm:block">
              <h1 className="font-grift font-bold text-lg text-txt-primary tracking-tight">SENTINEL</h1>
              <p className="text-[10px] text-txt-tertiary tracking-widest uppercase">Intrusion Detection</p>
            </div>
          </div>

          {/* Desktop Navigation */}
          <nav className="hidden lg:block">
            <div className="bg-surface border-2 border-txt-primary p-1.5 inline-flex gap-1 shadow-[3px_3px_0px_0px_#2D2A26]">
              {tabs.map((tab) => {
                const Icon = tab.icon;
                const isActive = viewMode === tab.id;
                return (
                  <button
                    key={tab.id}
                    onClick={() => setViewMode(tab.id)}
                    className={`
                      font-grift font-medium px-5 py-2.5 transition-all duration-150
                      flex items-center gap-2 text-sm border-2
                      ${isActive
                        ? 'bg-accent-primary text-txt-primary border-txt-primary shadow-[2px_2px_0px_0px_#2D2A26]'
                        : 'text-txt-secondary hover:text-txt-primary hover:bg-accent-cream border-transparent'
                      }
                    `}
                  >
                    <Icon className="w-4 h-4" />
                    {tab.name}
                  </button>
                );
              })}
            </div>
          </nav>

          {/* Status Indicator */}
          <div className="flex items-center gap-3">
            <div className="hidden md:flex items-center gap-2 px-3 py-1.5 bg-surface border-2 border-txt-primary shadow-[2px_2px_0px_0px_#2D2A26]">
              <div className={`w-2 h-2 rounded-full ${isOnline ? 'bg-emerald-500 animate-pulse' : 'bg-red-500'}`} />
              <span className="text-xs text-txt-secondary">{isOnline ? 'Online' : 'Offline'}</span>
            </div>

            <button
              className="lg:hidden p-2 border-2 border-txt-primary hover:bg-accent-cream transition-colors"
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            >
              <svg className="w-6 h-6 text-txt-secondary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                {mobileMenuOpen ? (
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                ) : (
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
                )}
              </svg>
            </button>
          </div>
        </div>

        {/* Mobile Navigation */}
        {mobileMenuOpen && (
          <div className="lg:hidden border-t-2 border-txt-primary animate-slide-up bg-surface">
            <div className="p-4 space-y-1">
              {tabs.map((tab) => {
                const Icon = tab.icon;
                const isActive = viewMode === tab.id;
                return (
                  <button
                    key={tab.id}
                    onClick={() => {
                      setViewMode(tab.id);
                      setMobileMenuOpen(false);
                    }}
                    className={`
                      w-full flex items-center gap-3 px-4 py-3 transition-all border-2
                      ${isActive
                        ? 'bg-accent-primary text-txt-primary border-txt-primary'
                        : 'text-txt-secondary hover:bg-accent-cream border-transparent'
                      }
                    `}
                  >
                    <Icon className="w-5 h-5" />
                    <div className="text-left">
                      <div className="font-medium text-sm">{tab.name}</div>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>
        )}
      </header>

      {/* Main Content */}
      <main className="max-w-[1920px] mx-auto">
        {viewMode === 'home' && <HomePage />}

        {viewMode === 'cyber-range' && <CyberRange />}

        {viewMode === 'network-lab' && <NetworkLab />}

        {viewMode === 'manual' && <ManualTestPage />}

        {viewMode === 'suite' && (
          <div className="p-4 md:p-6 animate-fade-in">
            <ExpandedTestSuite />
          </div>
        )}

        {viewMode === 'analytics' && (
          <div className="p-4 md:p-6 animate-fade-in">
            <EnhancedAnalyticsDashboard />
          </div>
        )}

        {viewMode === 'metrics' && (
          <div className="p-4 md:p-6 animate-fade-in">
            <ModelMetricsDashboard />
          </div>
        )}
      </main>

      {/* Mobile Status Bar */}
      <div className="md:hidden fixed bottom-4 left-4 right-4 z-40">
        <div className="bg-surface/80 backdrop-blur-xl border border-white/10 rounded-2xl p-3 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className={`w-2 h-2 rounded-full ${isOnline ? 'bg-emerald-500 animate-pulse' : 'bg-red-500'}`} />
            <span className="text-xs font-medium text-txt-secondary">
              {isOnline ? 'System Online' : 'Disconnected'}
            </span>
          </div>
          <div className="flex items-center gap-2 text-xs text-txt-tertiary">
            <Wifi className="w-3.5 h-3.5" />
            <span>Port 5001</span>
          </div>
        </div>
      </div>
    </div>
  );
}
