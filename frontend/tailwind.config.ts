import type { Config } from 'tailwindcss';

const config: Config = {
  darkMode: ['class'],
  content: [
    './src/pages/**/*.{js,ts,jsx,tsx,mdx}',
    './src/components/**/*.{js,ts,jsx,tsx,mdx}',
    './src/app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    container: {
      center: true,
      padding: '2rem',
      screens: {
        '2xl': '1400px',
      },
    },
    extend: {
      colors: {
        // Binance-inspired dark theme colors
        background: {
          DEFAULT: '#0b0e11',
          secondary: '#1e2329',
          tertiary: '#2b3139',
        },
        foreground: {
          DEFAULT: '#eaecef',
          muted: '#848e9c',
        },
        accent: {
          DEFAULT: '#f0b90b',
          hover: '#fcd535',
          muted: '#f0b90b20',
        },
        success: {
          DEFAULT: '#0ecb81',
          muted: '#0ecb8120',
        },
        danger: {
          DEFAULT: '#f6465d',
          muted: '#f6465d20',
        },
        border: {
          DEFAULT: '#2b3139',
          light: '#3c4451',
        },
        card: {
          DEFAULT: '#1e2329',
          hover: '#2b3139',
        },
        input: {
          DEFAULT: '#2b3139',
          focus: '#3c4451',
        },
        ring: '#f0b90b',
        primary: {
          DEFAULT: '#f0b90b',
          foreground: '#0b0e11',
        },
        secondary: {
          DEFAULT: '#2b3139',
          foreground: '#eaecef',
        },
        destructive: {
          DEFAULT: '#f6465d',
          foreground: '#eaecef',
        },
        muted: {
          DEFAULT: '#2b3139',
          foreground: '#848e9c',
        },
        popover: {
          DEFAULT: '#1e2329',
          foreground: '#eaecef',
        },
      },
      borderRadius: {
        lg: '0.5rem',
        md: '0.375rem',
        sm: '0.25rem',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'Menlo', 'monospace'],
      },
      fontSize: {
        'xs': ['0.75rem', { lineHeight: '1rem' }],
        'sm': ['0.875rem', { lineHeight: '1.25rem' }],
        'base': ['1rem', { lineHeight: '1.5rem' }],
        'lg': ['1.125rem', { lineHeight: '1.75rem' }],
        'xl': ['1.25rem', { lineHeight: '1.75rem' }],
        '2xl': ['1.5rem', { lineHeight: '2rem' }],
        '3xl': ['1.875rem', { lineHeight: '2.25rem' }],
        '4xl': ['2.25rem', { lineHeight: '2.5rem' }],
      },
      keyframes: {
        'accordion-down': {
          from: { height: '0' },
          to: { height: 'var(--radix-accordion-content-height)' },
        },
        'accordion-up': {
          from: { height: 'var(--radix-accordion-content-height)' },
          to: { height: '0' },
        },
        'fade-in': {
          from: { opacity: '0' },
          to: { opacity: '1' },
        },
        'fade-out': {
          from: { opacity: '1' },
          to: { opacity: '0' },
        },
        'slide-in': {
          from: { transform: 'translateX(-100%)' },
          to: { transform: 'translateX(0)' },
        },
        'slide-out': {
          from: { transform: 'translateX(0)' },
          to: { transform: 'translateX(-100%)' },
        },
        shimmer: {
          '0%': { backgroundPosition: '-200% 0' },
          '100%': { backgroundPosition: '200% 0' },
        },
        pulse: {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '0.5' },
        },
      },
      animation: {
        'accordion-down': 'accordion-down 0.2s ease-out',
        'accordion-up': 'accordion-up 0.2s ease-out',
        'fade-in': 'fade-in 0.2s ease-out',
        'fade-out': 'fade-out 0.2s ease-out',
        'slide-in': 'slide-in 0.3s ease-out',
        'slide-out': 'slide-out 0.3s ease-out',
        shimmer: 'shimmer 2s infinite linear',
        pulse: 'pulse 2s infinite',
      },
      boxShadow: {
        'card': '0 2px 8px rgba(0, 0, 0, 0.3)',
        'card-hover': '0 4px 16px rgba(0, 0, 0, 0.4)',
        'dropdown': '0 4px 12px rgba(0, 0, 0, 0.5)',
      },
    },
  },
  plugins: [require('tailwindcss-animate')],
};

export default config;
