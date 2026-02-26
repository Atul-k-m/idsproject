import React from 'react'

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
    variant?: 'primary' | 'secondary' | 'ghost' | 'danger' | 'success'
    size?: 'sm' | 'md' | 'lg'
    children: React.ReactNode
}

export function Button({
    variant = 'primary',
    size = 'md',
    children,
    className = '',
    disabled,
    ...props
}: ButtonProps) {
    const baseStyles = `
    font-grift font-semibold transition-all duration-150 
    active:translate-x-0.5 active:translate-y-0.5 active:shadow-none
    disabled:opacity-50 disabled:cursor-not-allowed disabled:active:translate-x-0 disabled:active:translate-y-0
    inline-flex items-center justify-center gap-2
    border-2 border-txt-primary
  `

    const variants = {
        primary: 'bg-accent-primary hover:bg-accent-secondary text-txt-primary shadow-[3px_3px_0px_0px_#2D2A26]',
        secondary: 'bg-surface hover:bg-surface-elevated text-txt-primary shadow-[3px_3px_0px_0px_#2D2A26]',
        ghost: 'bg-transparent hover:bg-accent-cream text-txt-secondary hover:text-txt-primary border-transparent hover:border-txt-primary',
        danger: 'bg-red-200 hover:bg-red-300 text-red-900 border-red-900 shadow-[3px_3px_0px_0px_#7f1d1d]',
        success: 'bg-emerald-200 hover:bg-emerald-300 text-emerald-900 border-emerald-900 shadow-[3px_3px_0px_0px_#064e3b]',
    }

    const sizes = {
        sm: 'px-3 py-1.5 text-sm',
        md: 'px-4 py-2.5 text-sm',
        lg: 'px-6 py-3 text-base',
    }

    return (
        <button
            className={`${baseStyles} ${variants[variant]} ${sizes[size]} ${className}`}
            disabled={disabled}
            {...props}
        >
            {children}
        </button>
    )
}
