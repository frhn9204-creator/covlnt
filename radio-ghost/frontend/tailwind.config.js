/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        'radio': {
          950: '#0e0400',
          900: '#1a1008',
          800: '#2d1a0f',
          700: '#45270a',
          600: '#633508',
          500: '#894801',
          400: '#b96200',
          300: '#d97706',
          200: '#f59e0b',
          100: '#fbbf24',
        },
      },
      fontFamily: {
        serif: ['Cormorant Garamond', 'serif'],
        sans: ['Inter', 'sans-serif'],
        mono: ['IBM Plex Mono', 'monospace'],
      },
    },
  },
  plugins: [],
}