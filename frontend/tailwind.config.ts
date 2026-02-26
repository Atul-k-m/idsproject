import type { Config } from 'tailwindcss'

const config: Config = {
    content: [
        './app/**/*.{js,ts,jsx,tsx,mdx}',
        './components/**/*.{js,ts,jsx,tsx,mdx}',
    ],
    theme: {
        extend: {
            fontFamily: {
                grift: ['var(--font-grift)', 'Inter', 'system-ui', 'sans-serif'],
                sans: ['Inter', 'system-ui', 'sans-serif'],
                mono: ['JetBrains Mono', 'SF Mono', 'Consolas', 'monospace'],
            },
            colors: {
                // Notebook/Crayon Base - slightly darker creams
                'base': {
                    bg: '#ECE4DB',       // Paper cream (darker)
                    DEFAULT: '#E8E8E4',  // Warm paper
                },
                'surface': {
                    DEFAULT: '#F8EDEB',  // Card surface
                    elevated: '#FAE1DD', // Elevated cards
                    hover: '#FCD5CE',    // Hover state
                },

                // Crayon Accent Colors
                'accent': {
                    primary: '#FEC89A',    // Crayon orange
                    secondary: '#FFD7BA',  // Light peach crayon
                    tertiary: '#FFE5D9',   // Soft fill
                    coral: '#FEC5BB',      // Warm coral crayon
                    cream: '#FAE1DD',      // Background fill
                    sage: '#D8E2DC',       // Sage green crayon
                    neutral: '#E8E8E4',    // Paper tone
                },

                // Ink/Pencil Text - dark, bold strokes
                'txt': {
                    primary: '#2D2A26',    // Dark charcoal ink
                    secondary: '#4A4541',  // Medium ink
                    tertiary: '#6B6560',   // Faded pencil
                    disabled: '#9A9590',   // Light graphite
                },

                // Border colors - bold crayon strokes
                'border': {
                    DEFAULT: '#2D2A26',    // Dark ink border
                    light: '#6B6560',      // Lighter border
                    accent: '#8B4513',     // Brown crayon
                },
            },
            backdropBlur: {
                xs: '2px',
            },
            animation: {
                'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
                'slide-up': 'slideUp 0.3s ease-out forwards',
                'slide-right': 'slideRight 0.3s ease-out forwards',
                'fade-in': 'fadeIn 0.2s ease-out forwards',
                'scale-in': 'scaleIn 0.2s ease-out forwards',
                'glow': 'glow 2s ease-in-out infinite',
            },
            keyframes: {
                slideUp: {
                    '0%': { transform: 'translateY(10px)', opacity: '0' },
                    '100%': { transform: 'translateY(0)', opacity: '1' },
                },
                slideRight: {
                    '0%': { transform: 'translateX(-10px)', opacity: '0' },
                    '100%': { transform: 'translateX(0)', opacity: '1' },
                },
                fadeIn: {
                    '0%': { opacity: '0' },
                    '100%': { opacity: '1' },
                },
                scaleIn: {
                    '0%': { transform: 'scale(0.95)', opacity: '0' },
                    '100%': { transform: 'scale(1)', opacity: '1' },
                },
                glow: {
                    '0%, 100%': { boxShadow: '0 0 20px rgba(254, 200, 154, 0.2)' },
                    '50%': { boxShadow: '0 0 40px rgba(254, 200, 154, 0.4)' },
                },
            },
        },
    },
    plugins: [],
}
export default config
