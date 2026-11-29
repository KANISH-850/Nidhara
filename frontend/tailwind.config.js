/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        nidhara: {
          cream: '#FAF8F5',
          navy: '#0F2942',
          slate: '#4A5D73',
          green: '#15803D',
          greenLight: '#16A34A',
          mint: '#ECFDF5',
          mintBorder: '#A7F3D0',
          orange: '#EA580C',
          orangeLight: '#FFF7ED',
        },
      },
      fontFamily: {
        sans: ['Inter', 'Noto Sans Tamil', 'Noto Sans Devanagari', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
