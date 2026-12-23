// Kymera Group — navigation behaviour. The menu and footer HTML live in tools/build.py and are written into every page.
(function () {
  const burger = document.querySelector('.nav-burger');
  const navLinks = document.querySelector('.nav-links');
  const phone = () => window.innerWidth <= 960;
  if (!burger || !navLinks) return;

  function setMenu(open) {
    burger.classList.toggle('open', open);
    navLinks.classList.toggle('open', open);
    burger.setAttribute('aria-expanded', open);
    document.body.style.overflow = open ? 'hidden' : '';
  }
  burger.addEventListener('click', () => setMenu(!navLinks.classList.contains('open')));
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && navLinks.classList.contains('open')) { setMenu(false); burger.focus(); }
  });
  window.addEventListener('resize', () => { if (!phone()) setMenu(false); });

  const path = location.pathname.replace(/\.html$/, '').replace(/\/$/, '') || '/';
  navLinks.querySelectorAll(':scope > li').forEach(li => {
    const link = li.querySelector(':scope > a');
    const menu = li.querySelector(':scope > .nav-dropdown');
    if ([...li.querySelectorAll('a')].some(a => a.getAttribute('href') === path)) link.classList.add('active');
    if (path.startsWith('/machine-') && link.getAttribute('href') === '/machinery') link.classList.add('active');
    if (path.startsWith('/blog') && link.getAttribute('href') === '/blog') link.classList.add('active');
    if (!menu) return;
    let timer;
    // On phones the first tap opens the list; the list repeats the parent page as its first link.
    link.addEventListener('click', e => {
      if (phone()) { e.preventDefault(); li.classList.toggle('open'); link.setAttribute('aria-expanded', li.classList.contains('open')); }
    });
    li.addEventListener('mouseenter', () => { if (!phone()) { clearTimeout(timer); li.classList.add('open'); } });
    li.addEventListener('mouseleave', () => { if (!phone()) timer = setTimeout(() => li.classList.remove('open'), 140); });
  });
  window.addEventListener('pageshow', () => navLinks.querySelectorAll('li.open').forEach(li => li.classList.remove('open')));

  // Older pages carry their own .reveal styles; make sure nothing stays hidden.
  document.querySelectorAll('.reveal').forEach(el => el.classList.add('visible'));
})();
