// La barre « Télécharger SakinApp » du téléphone : cachée sur le premier écran,
// elle apparaît en douceur quand les badges du haut sortent de l'écran par le haut, et se recache quand on remonte.
(function () {
  var racine = document.documentElement;
  racine.classList.add('js-barre');
  document.addEventListener('DOMContentLoaded', function () {
    var barre = document.querySelector('.barreM');
    var badges = document.querySelector('.ouverture .boutons');
    if (!barre || !badges) { racine.classList.remove('js-barre'); return; }
    function maj() { barre.classList.toggle('visible', badges.getBoundingClientRect().bottom < 0); }
    // L'observateur suit les badges ; l'écoute du défilement (passive, très légère) sert de filet
    // pour les navigateurs qui ne l'ont pas ou qui le déclenchent en retard.
    if ('IntersectionObserver' in window) new IntersectionObserver(maj).observe(badges);
    window.addEventListener('scroll', maj, { passive: true });
    maj();
  });
})();
