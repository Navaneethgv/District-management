/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./app/templates/**/*.html",
    "./app/static/js/**/*.js"
  ],
  theme: {
    extend: {
      colors: {
        'primary': '#1e40af',
        'secondary': '#475569',
      }
    },
  },
  plugins: [],
}
