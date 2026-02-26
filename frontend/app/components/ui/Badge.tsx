import React from 'react'

interface BadgeProps {
    variant: 'critical' | 'high' | 'medium' | 'low' | 'success' | 'blocked' | 'passed' | 'neutral' | 'peach'
    children: React.ReactNode
    className?: string
    pulse?: boolean
}

export function Badge({ variant, children, className = '', pulse = false }: BadgeProps) {
    const variants = {
        critical: 'bg-red-200 text-red-900 border-red-900',
        high: 'bg-orange-200 text-orange-900 border-orange-900',
        medium: 'bg-amber-200 text-amber-900 border-amber-900',
        low: 'bg-blue-200 text-blue-900 border-blue-900',
        success: 'bg-emerald-200 text-emerald-900 border-emerald-900',
        blocked: 'bg-red-200 text-red-900 border-red-900',
        passed: 'bg-emerald-200 text-emerald-900 border-emerald-900',
        neutral: 'bg-surface text-txt-secondary border-txt-tertiary',
        peach: 'bg-accent-primary text-txt-primary border-txt-primary',
    }

    return (
        <span
            className={`
        inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-bold uppercase tracking-wide
        border-2 shadow-[2px_2px_0px_0px_currentColor]
        ${variants[variant]} 
        ${pulse ? 'animate-pulse' : ''}
        ${className}
      `}
        >
            {children}
        </span>
    )
}
