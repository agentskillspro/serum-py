/** @type {import('tailwindcss').Config} */
export default {
  content: [
    './index.html',
    './src/**/*.{vue,js,ts,jsx,tsx}',
  ],
  theme: {
    extend: {
      colors: {
        // Serum brand colors
        serum: {
          50: '#f0f9ff',
          100: '#e0f2fe',
          200: '#bae6fd',
          300: '#7dd3fc',
          400: '#38bdf8',
          500: '#0ea5e9',
          600: '#0284c7',
          700: '#0369a1',
          800: '#075985',
          900: '#0c4a6e',
        },
        // Assessment level colors
        assessment: {
          excellent: '#22c55e',
          good: '#84cc16',
          moderate: '#eab308',
          poor: '#f97316',
          critical: '#ef4444',
        },
      },
    },
  },
  plugins: [
    require('@tailwindcss/forms'),
  ],
}
