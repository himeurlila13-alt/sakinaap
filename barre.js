// La barre « Télécharger SakinApp » du téléphone : cachée sur le premier écran,
// elle apparaît en douceur quand les badges du haut sortent de l'écran par le haut, et se recache quand on remonte.
(function () {
  var racine = document.documentElement;
  racine.classList.add('js-barre');
  document.addEventListener('DOMContentLoaded', function () {
    var barre = document.querySelector('.barreM');
    var badges = document.querySelector('.ouverture .boutons');
    if (!barre || !badges) { racine.classList.remove('js-barre'); return; }
    // Sur iPhone et Android, la barre mène droit au bon store ; ailleurs, elle garde le lien vers le bas de page.
    var ua = navigator.userAgent;
    if (/iPhone|iPad|iPod/.test(ua)) barre.href = 'https://apps.apple.com/fr/app/sakinapp/id6823710440';
    else if (/Android/.test(ua)) barre.href = 'https://play.google.com/store/apps/details?id=com.sakinaap.app';
    // Un seul appel visible à la fois : la barre se cache quand les badges du bas de page sont à l'écran.
    var fin = document.querySelector('#telecharger .boutons');
    function maj() {
      var finVisible = fin && fin.getBoundingClientRect().top < window.innerHeight;
      barre.classList.toggle('visible', badges.getBoundingClientRect().bottom < 0 && !finVisible);
    }
    // L'observateur suit les badges ; l'écoute du défilement (passive, très légère) sert de filet
    // pour les navigateurs qui ne l'ont pas ou qui le déclenchent en retard.
    if ('IntersectionObserver' in window) new IntersectionObserver(maj).observe(badges);
    window.addEventListener('scroll', maj, { passive: true });
    maj();
  });
})();
