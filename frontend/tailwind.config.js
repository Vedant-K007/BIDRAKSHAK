/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        navy: '#10243A',
        primary: '#2563EB',
        cyanAccent: '#0891B2',
        surfaceBg: '#F5F7FA',
        ink: '#172B4D',
        mutedInk: '#64748B',
        borderSubtle: '#E2E8F0',
      },
    },
  },
  plugins: [],
};

