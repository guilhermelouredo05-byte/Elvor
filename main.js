(() => {
  const body = document.body, burger = document.getElementById('burger'), menu = document.getElementById('menu');
  const setMenu = o => { body.classList.toggle('menu-open', o); burger.setAttribute('aria-expanded', o); };
  burger.addEventListener('click', e => { e.stopPropagation(); setMenu(!body.classList.contains('menu-open')); });
  document.addEventListener('click', e => { if (body.classList.contains('menu-open') && !menu.contains(e.target)) setMenu(false); });
  menu.addEventListener('click', e => { if (e.target.tagName === 'A') setMenu(false); });
  document.addEventListener('keydown', e => e.key === 'Escape' && setMenu(false));

  const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } }), { threshold: .12 });
  document.querySelectorAll('.reveal').forEach(el => io.observe(el));

  // fundo: rede de partículas em tons de cinza
  const cv = document.getElementById('bg'), ctx = cv.getContext('2d');
  if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
    let w, h, pts = [], raf;
    const init = () => {
      w = cv.width = innerWidth; h = cv.height = innerHeight;
      const n = Math.min(90, Math.floor(w * h / 18000));
      pts = Array.from({ length: n }, () => ({ x: Math.random() * w, y: Math.random() * h, vx: (Math.random() - .5) * .3, vy: (Math.random() - .5) * .3 }));
    };
    const draw = () => {
      ctx.clearRect(0, 0, w, h);
      for (const p of pts) {
        p.x += p.vx; p.y += p.vy;
        if (p.x < 0 || p.x > w) p.vx *= -1; if (p.y < 0 || p.y > h) p.vy *= -1;
        ctx.fillStyle = 'rgba(255,255,255,.55)'; ctx.fillRect(p.x, p.y, 1.6, 1.6);
      }
      for (let i = 0; i < pts.length; i++) for (let j = i + 1; j < pts.length; j++) {
        const d = Math.hypot(pts[i].x - pts[j].x, pts[i].y - pts[j].y);
        if (d < 140) { ctx.strokeStyle = `rgba(255,255,255,${.12 * (1 - d / 140)})`; ctx.beginPath(); ctx.moveTo(pts[i].x, pts[i].y); ctx.lineTo(pts[j].x, pts[j].y); ctx.stroke(); }
      }
      raf = requestAnimationFrame(draw);
    };
    init(); draw(); addEventListener('resize', init);
    document.addEventListener('visibilitychange', () => document.hidden ? cancelAnimationFrame(raf) : draw());
  }

  // formulário de orçamento
  const f = document.getElementById('orc');
  if (f) f.addEventListener('submit', async e => {
    e.preventDefault();
    const msg = document.getElementById('msg'), btn = f.querySelector('button'), v = n => f.elements[n].value.trim();
    msg.className = 'msg';
    if (v('nome').length < 2 || v('whatsapp').replace(/\D/g, '').length < 10 || !v('descricao')) {
      msg.className = 'msg err'; msg.textContent = 'Preencha nome, WhatsApp (com DDD) e a descrição.'; return;
    }
    const data = { site: v('site'), nome: v('nome'), whatsapp: v('whatsapp'), email: v('email'), empresa: v('empresa'), tipo: v('tipo'), prazo: v('prazo'), faixa: v('faixa'), descricao: v('descricao'),
      funcionalidades: [...f.querySelectorAll('.chk input:checked')].map(c => c.value) };
    btn.disabled = true; btn.textContent = 'Enviando...';
    try {
      const r = await fetch('/api/orcamento', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
      const j = await r.json();
      if (!j.ok) throw new Error(j.erro || 'Erro ao enviar.');
      f.hidden = true; document.getElementById('zap').href = j.whatsapp; document.getElementById('ok').hidden = false;
      setTimeout(() => { location.href = j.whatsapp; }, 700);
    } catch (err) {
      msg.className = 'msg err'; msg.textContent = err.message || 'Não foi possível enviar. Tente novamente.';
      btn.disabled = false; btn.textContent = 'Enviar pelo WhatsApp';
    }
  });
})();
