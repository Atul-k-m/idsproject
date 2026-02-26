import React from 'react'

interface GlassCardProps {
    children: React.ReactNode
    className?: string
    hover?: boolean
    glow?: boolean
    onClick?: () => void
}

export function GlassCard({
    children,
    className = '',
    hover = true,
    glow = false,
    onClick
}: GlassCardProps) {
    return (
        <div
            onClick={onClick}
            className={`
        bg-surface border-2 border-txt-primary
        ${hover ? 'hover:bg-surface-elevated hover:translate-x-0.5 hover:-translate-y-0.5 transition-all duration-150 cursor-pointer' : ''}
        ${glow ? 'shadow-[4px_4px_0px_0px_#2D2A26]' : 'shadow-[3px_3px_0px_0px_#2D2A26]'}
        ${className}
      `}
        >
            {children}
        </div>
    )
}
