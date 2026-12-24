// Page d'accueil, version B « La carte de saison ». Fichier à part : la CSP du site interdit les scripts écrits dans la page.
// Chargé dans <head> : pose tout de suite la classe « js » (sans script, tout reste visible), puis attend la page.
document.documentElement.classList.add('js');
document.addEventListener('DOMContentLoaded', function () {
  var calme = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var body = document.body;
  var vu = function (cb, opts) { return new IntersectionObserver(function (es) { es.forEach(cb); }, opts); };

  // La page prend la saison de la section qui passe au milieu de l'écran.
  function saison(s) {
    if (!s || body.dataset.s === s) return;
    body.dataset.s = s;
    document.querySelectorAll('.roue img').forEach(function (i) { i.classList.toggle('on', i.dataset.s === s); });
    document.querySelectorAll('.saison').forEach(function (d) { d.classList.toggle('actif', d.dataset.saison === s); });
  }
  var obsS = vu(function (e) { if (e.isIntersecting) saison(e.target.dataset.saison); }, { rootMargin: '-48% 0px -48% 0px' });
  document.querySelectorAll('[data-saison]').forEach(function (c) { obsS.observe(c); });

  // Un par un : chaque élément arrive une seule fois, avec 110 ms d'écart entre voisins.
  var obsR = vu(function (e) {
    if (!e.isIntersecting) return;
    var freres = Array.prototype.filter.call(e.target.parentNode.children, function (x) { return x.classList.contains('rev'); });
    e.target.style.transitionDelay = (calme ? 0 : Math.max(0, freres.indexOf(e.target)) * 110) + 'ms';
    e.target.classList.add('vu');
    obsR.unobserve(e.target);
  }, { threshold: 0.15 });
  document.querySelectorAll('.rev').forEach(function (r) { obsR.observe(r); });

  // Les trois étiquettes arrivent une par une sur le téléphone.
  document.querySelectorAll('.bulle').forEach(function (b, k) { setTimeout(function () { b.classList.add('on'); }, calme ? 0 : 900 + k * 900); });

  // Fonctions : sur ordinateur, l'écran du téléphone fixe suit la fonction qui passe au milieu de l'écran.
  var lignes = document.querySelectorAll('.fus .liste > div'), ecranF = document.getElementById('ecranF');
  function montrer(i) {
    Array.prototype.forEach.call(lignes, function (l, k) { l.classList.toggle('actif', k === i); });
    if (ecranF) Array.prototype.forEach.call(ecranF.children, function (v, k) { v.classList.toggle('on', k === i); });
  }
  var obsF = vu(function (e) { if (e.isIntersecting) montrer(Array.prototype.indexOf.call(lignes, e.target)); }, { rootMargin: '-45% 0px -45% 0px' });
  lignes.forEach(function (l) { obsF.observe(l); });

  // Barre du bas (téléphone) : elle apparaît une fois les badges du haut dépassés.
  var barre = document.getElementById('barre-bas'), badges = document.querySelector('.ouverture .boutons');
  if (barre && badges) vu(function (e) { barre.classList.toggle('on', !e.isIntersecting && e.boundingClientRect.top < 0); }).observe(badges);

  if (calme) return;

  // Le téléphone du haut, légèrement incliné, se redresse au défilement et suit un peu la souris sur ordinateur.
  var tel = document.getElementById('tel'), mx = 0, my = 0, attente = false;
  if (!tel) return;
  function poser() {
    attente = false;
    var petit = innerWidth < 760, p = Math.min(1, scrollY / (petit ? 520 : 380)), k = petit ? .6 : 1;
    tel.style.setProperty('--ry', (-9 * k * (1 - p) + mx * 4) + 'deg');
    tel.style.setProperty('--rx', (4 * k * (1 - p) - my * 3) + 'deg');
    tel.style.setProperty('--rz', (1 * k * (1 - p)) + 'deg');
  }
  function demander() { if (!attente) { attente = true; requestAnimationFrame(poser); } }
  addEventListener('scroll', demander, { passive: true });
  addEventListener('mousemove', function (e) { mx = e.clientX / innerWidth - .5; my = e.clientY / innerHeight - .5; demander(); });
  poser();
});
