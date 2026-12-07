/* Spanish cut of the film (movie.html?lang=es). Captions line up one-to-one with movie/script.js: the acting is
   timed to the caption index, so keep the same number of chunks per spread, each with the same meaning. */
window.FILM_LANG = window.FILM_LANG || {};
window.FILM_LANG.es = {
  film: {
    cover: { chapter: 'Brian &amp; Marlin', title: 'Nuestra historia de amor' },
    spreads: {
      title: [
        'De compañeros de trabajo en Walmart', 'a esposo y esposa.'
      ],
      walmart: [
        'Nuestra historia comenzó en el lugar más inesperado…', { t: 'Walmart.', hold: 0.3 },
        'Lo que empezó como dos compañeros de trabajo', 'pronto se convirtió en algo', 'que ninguno de los dos veía venir.',
        'Al principio, solo nos cruzábamos', 'durante los turnos.',
        'Ella era un poco tímida', 'y se ponía nerviosa con la gente,', 'mientras que él siempre era amable y fácil de tratar.',
        'Había algo que nos hacía sentir', 'curiosidad el uno por el otro,',
        'y, con el tiempo, nuestras conversaciones', 'se convirtieron en algo más.'
      ],
      lunch: [
        'Nuestra primera conexión de verdad surgió', 'durante una hora de almuerzo que nos asignaron.',
        'Lo que iba a ser un descanso rápido', 'se convirtió en horas hablando y riéndonos.',
        'Desde entonces, el almuerzo se volvió lo nuestro,', 'y, de alguna manera, siempre terminábamos', 'esperando con ganas el siguiente.'
      ],
      adventures: [
        'A medida que nos fuimos acercando,', 'tuvimos que ponernos creativos con nuestras citas.',
        'Por tener papás estrictos,', 'nuestras primeras pequeñas aventuras incluían', 'pasear juntos a Oliver,',
        'y, con el tiempo, su hermanita', 'se convirtió en nuestra chaperona no oficial,', 'acompañándonos en prácticamente todas las citas.',
        'Entre paseos con el perro, desvelos,', 'y hasta perseguir un Uber', 'para recuperar un teléfono olvidado,', 'empezamos a crear nuestros propios recuerdos.'
      ],
      movies: [
        'Nuestra primera cita oficial fuera del trabajo', 'fue en el cine.',
        'Marlin tuvo que fingir', 'que iba a salir con una amiga…', '¡solo para poder ir a la cita con Brian!',
        'Ni siquiera nos sentamos juntos,', '¡pero por algo se empieza!'
      ],
      fate: [
        'En algún punto del camino, también descubrimos', 'que estábamos destinados a cruzarnos de nuevo.',
        'Cuando la animaron a ir a la universidad', 'y hasta estaba pensando en dejar Walmart,',
        'descubrió, sin esperarlo,', 'que él estudiaba en esa misma universidad.',
        'Lo que parecía una coincidencia', { t: 'se sintió un poco más como el destino.', hold: 0.4 }
      ],
      official: [
        'El 7 de febrero de 2024,', 'por fin hicimos oficial nuestra relación…',
        'aunque él sigue insistiendo', 'en que creía que ya éramos novios.',
        'Estudiábamos juntos,', 'trabajábamos juntos', { t: 'y nos dimos el primer beso el Día de San Valentín.', sfx: 'sparkle', hold: 0.4 }
      ],
      home: [
        'Con el paso del tiempo, seguimos', 'construyendo nuestra vida juntos.',
        'Con el tiempo nos fuimos a vivir juntos…', 'y cuando Marlin se mudó de su casa,', '¡sacó sus cosas a escondidas por la ventana!',
        'Recibimos a Cherry, nuestra primera perrita juntos,', 'y más adelante compramos nuestra propia casa.'
      ],
      japan: [
        'Para nuestro segundo aniversario,', 'viajamos a Japón,', 'donde empezó otro capítulo inolvidable.',
        'Probamos muchísima comida…', 'y ahí era cuando Brian iba a pedirle matrimonio…',
        { t: '…¡pero Marlin se intoxicó con la comida!', hold: 0.4 }
      ],
      proposal: [
        'Así que, en su cumpleaños,', 'él se arrodilló', 'y le pidió pasar la vida entera con él,',
        'frente a las familias de los dos.', { t: '¡Dijo que SÍ!', sfx: 'sparkle', hold: 0.8 }
      ],
      date: [
        'Y ahora, después de tres años juntos,', 'por fin lo vamos a hacer oficial', '¡de una manera totalmente nueva!',
        { t: 'El 6 de febrero de 2027', sfx: 'sparkle', hold: 0.8 }, { t: 'diremos «Sí, acepto».', hold: 0.9 },
        'Al principio queríamos el 7 de febrero,', 'nuestro aniversario,', 'pero, al parecer, celebrar en domingo', '¡no era la idea de una buena fiesta para todos!'
      ],
      next: [
        'De compañeros en Walmart a compañeros de clase,', 'papás perrunos, dueños de casa', 'y ahora esposo y esposa,',
        'nuestra historia ha estado llena de giros inesperados,', 'risas y un poquito de destino.',
        'No vemos la hora de celebrar', { t: '¡el próximo capítulo con ustedes!', hold: 0.5 },
        { t: 'Con amor, Brian y Marlin', hold: 0.6 }
      ]
    },
    endCard: { t: '¡Nos vemos el 6 de febrero de 2027!' },
    finale: { chapter: 'Brian &amp; Marlin', title: 'Aparta la fecha', date: '6 de febrero de 2027', cover: '6 &middot; FEBRERO &middot; 2027' },
    credit: 'Música: «Salut d’Amour» de Edward Elgar, interpretada por Emanuel Salvador y Pau Casan (Wikimedia Commons, CC BY 3.0)'
  },
  // chapter label + title shown above the book for each spread
  spreads: {
    title: { chapter: 'Brian &amp; Marlin', title: 'Nuestra historia de amor' },
    walmart: { chapter: 'Capítulo 1', title: 'Donde todo comenzó' },
    lunch: { chapter: 'Capítulo 2', title: 'La hora del almuerzo' },
    adventures: { chapter: 'Capítulo 3', title: 'Pequeñas aventuras' },
    movies: { chapter: 'Capítulo 4', title: 'Nuestra primera cita' },
    fate: { chapter: 'Capítulo 5', title: 'Un poquito de destino' },
    official: { chapter: 'Capítulo 6', title: 'Lo hicimos oficial' },
    home: { chapter: 'Capítulo 7', title: 'Construyendo una vida' },
    japan: { chapter: 'Capítulo 8', title: '¡Japón!' },
    proposal: { chapter: 'Capítulo 9', title: 'La pregunta' },
    date: { chapter: 'Capítulo 10', title: 'Aparta la fecha' },
    next: { chapter: 'Nuestra historia hasta ahora', title: 'Continuará…' }
  }
};
