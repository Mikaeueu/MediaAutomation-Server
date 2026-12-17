// Tailwind compilado localmente (o painel funciona sem internet).
// Depois de mudar classes nos templates ou no JS, rode build_css.bat.
module.exports = {
  content: ['./app/templates/**/*.html', './app/static/js/**/*.js'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['system-ui', '-apple-system', '"Segoe UI"', 'Roboto', '"Helvetica Neue"', 'Arial', 'sans-serif'],
        serif: ['Georgia', '"Times New Roman"', 'serif'],
      },
      colors: {
        // Painel escuro do PC (desktop.html)
        brand: { 50: '#eef4ff', 100: '#dbe6ff', 400: '#7d92f8', 500: '#4f6df5', 600: '#3d54d4', 700: '#2f3fa3' },
        // Painel claro do celular
        fundo: '#F6F7F9',
        linha: '#E3E6EB',
        tinta: '#15171C',
        suave: '#5B6270',
        neutro: '#F1F2F5',
        azul: { DEFAULT: '#3B5BDB', claro: '#EEF2FF', escuro: '#2F4AC0' },
        vivo: { DEFAULT: '#D92D20', claro: '#FDECEA', texto: '#B42318' },
        ok: { DEFAULT: '#1F9D5C', claro: '#E7F6EE', texto: '#13653D' },
        atencao: { claro: '#FFF4E0', texto: '#8A5300' },
      },
    },
  },
  plugins: [],
};
