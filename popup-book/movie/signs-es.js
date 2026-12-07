/* Spanish for the words painted on the scenery (applied by movie.js when ?lang=es).
   'English text': 'texto'  |  { t: 'texto', s: fontScale }  |  [first occurrence, second, ...]
   Plain text only (no HTML entities). bySpread overrides `all` for one spread. */
window.FILM_SIGNS = window.FILM_SIGNS || {};
window.FILM_SIGNS.es = {
  all: {
    'This book belongs to': 'Este libro pertenece a',
    'est. February 7, 2024': { t: 'desde el 7 de febrero de 2024', s: 0.86 },
    'Our Love Story': { t: 'Nuestra historia de amor', s: 0.62 },
    'Aisle 7': { t: 'Pasillo 7', s: 0.82 },
    'SALE': { t: 'OFERTA', s: 0.78 },
    'Break Room': { t: 'Comedor', s: 1 },
    'NOW SHOWING': { t: 'EN CARTELERA', s: 0.92 },
    'TICKETS': 'BOLETOS',
    'POPCORN': { t: 'PALOMITAS', s: 0.82 },
    'CINEMA': 'CINE',
    'Welcome!': { t: '¡Bienvenidos!', s: 0.72 },
    'FEBRUARY': 'FEBRERO',
    'Official!': { t: '¡Oficial!', s: 0.95 },
    'Home Sweet Home': { t: 'Hogar dulce hogar', s: 0.9 },
    'SOLD': { t: 'VENDIDA', s: 0.66 },
    'KITCHEN': 'COCINA',
    "MARLIN'S SHOES": { t: 'ZAPATOS DE MARLIN', s: 0.84 },
    'TOKYO': 'TOKIO',
    'Happy Birthday': { t: '¡Feliz cumpleaños!', s: 0.84 },
    'She said YES!': '¡Dijo que SÍ!',
    'FEBRUARY 2027': 'FEBRERO 2027',
    'Feb 6': '6 feb',
    'Our family': { t: 'Nuestra familia', s: 0.78 },
    'Next chapter': { t: 'Próximo capítulo', s: 0.76 },
    'Forever': { t: 'Para siempre', s: 0.66 }
  },
  bySpread: {
    // calendar header, Monday first: L M M J V S D
    date: { 'M': 'L', 'T': ['M', 'J'], 'W': 'M', 'F': 'V', 'S': ['S', 'D'] }
  }
};
