/* Ronrondex — partie Sport : séances guidées tout en douceur, objectif de la semaine,
   jours d'affilée et activités notées à la main. Tout reste sur l'appareil. */
(() => {
  "use strict";
  const $ = (sel) => document.querySelector(sel);
  const R = () => window.Ronrondex;

  // ---------- Séances guidées ----------
  const rest = (s = 20) => ({ n: "Souffle", s, e: "🍃", tip: "Respire tranquillement. Une gorgée d'eau si tu veux.", rest: true });
  const SESSIONS = [
    {
      id: "reveil", name: "Réveil du chat", emoji: "🐈", level: "Tout doux",
      desc: "Étirements lents pour dérouiller le corps, au lever ou après l'écran.",
      steps: [
        { n: "Respire en grand", s: 40, e: "🌬️", tip: "Inspire par le nez en comptant jusqu'à 4, expire lentement jusqu'à 6." },
        { n: "Le dos du chat", s: 45, e: "🐈", tip: "À quatre pattes : arrondis le dos vers le plafond, puis creuse-le doucement, au rythme du souffle." },
        { n: "Le cou qui dit oui et non", s: 40, e: "🙂", tip: "Penche la tête en avant, puis tourne-la lentement à droite et à gauche. Sans forcer." },
        { n: "Cercles d'épaules", s: 40, e: "🔄", tip: "De grands cercles avec les épaules, vers l'arrière puis vers l'avant." },
        { n: "Grand étirement vers le ciel", s: 40, e: "🙆", tip: "Monte les bras, grandis-toi sur la pointe des pieds… puis relâche tout." },
        { n: "Flexion douce", s: 45, e: "🌿", tip: "Genoux un peu pliés, laisse descendre le buste, tête lourde. Remonte en déroulant le dos." },
        { n: "Torsion côté droit", s: 35, e: "↪️", tip: "Assis·e, main gauche sur le genou droit, tourne doucement le buste vers la droite." },
        { n: "Torsion côté gauche", s: 35, e: "↩️", tip: "Main droite sur le genou gauche, tourne doucement vers la gauche." },
        { n: "Le chat qui dort", s: 50, e: "😴", tip: "À genoux, fesses sur les talons, front au sol, bras devant. Respire, c'est tout." },
      ],
    },
    {
      id: "balade", name: "Balade découverte", emoji: "🚶", level: "Tout doux", outdoor: true,
      desc: "20 minutes de marche, avec un moment pour chasser les chats et les beaux endroits.",
      steps: [
        { n: "Marche tranquille", s: 180, e: "🚶", tip: "Épaules relâchées, regard loin devant. On se met en route doucement." },
        { n: "Marche active", s: 300, e: "💨", tip: "Accélère un peu : tu peux encore parler, mais plus chanter." },
        { n: "Chasse aux trouvailles", s: 240, e: "🔎", tip: "Ouvre l'œil : un chat sur un muret ? Un coin de ciel magnifique ? Prends-le en photo !" },
        { n: "Marche active", s: 300, e: "💨", tip: "On relance le pas. Balance bien les bras." },
        { n: "Retour au calme", s: 180, e: "🌙", tip: "Ralentis, respire profondément, regarde autour de toi." },
      ],
    },
    {
      id: "yoga", name: "Yoga tout doux", emoji: "🧘", level: "Tout doux",
      desc: "Dix minutes de postures simples pour se poser et respirer.",
      steps: [
        { n: "La montagne", s: 45, e: "🏔️", tip: "Debout, pieds bien ancrés, épaules basses. Sens ton poids sur tout le pied." },
        { n: "Salutation des bras", s: 45, e: "🙌", tip: "Inspire en montant les bras, expire en les redescendant devant toi." },
        { n: "Guerrier, jambe droite devant", s: 40, e: "🗡️", tip: "Grand pas en avant, genou avant plié au-dessus de la cheville, bras vers le ciel." },
        { n: "Guerrier, jambe gauche devant", s: 40, e: "🗡️", tip: "On change de côté. Garde le buste bien droit." },
        { n: "Chien tête en bas", s: 40, e: "🐕", tip: "Mains au sol, pousse les fesses vers le haut. Genoux pliés si besoin, c'est très bien." },
        { n: "Cobra doux", s: 40, e: "🐍", tip: "Allongé·e sur le ventre, soulève doucement la poitrine sur les avant-bras." },
        { n: "Le papillon", s: 50, e: "🦋", tip: "Assis·e, plantes de pieds collées, laisse les genoux tomber vers le sol." },
        { n: "Pince assise", s: 50, e: "🌾", tip: "Jambes tendues devant, penche-toi vers tes pieds sans forcer. Le dos reste long." },
        { n: "Le pont", s: 40, e: "🌉", tip: "Sur le dos, pieds au sol, monte le bassin et redescends lentement." },
        { n: "Torsion allongée à droite", s: 40, e: "↪️", tip: "Sur le dos, laisse tomber les genoux à droite, regard à gauche." },
        { n: "Torsion allongée à gauche", s: 40, e: "↩️", tip: "Genoux à gauche, regard à droite." },
        { n: "Relaxation", s: 90, e: "✨", tip: "Allongé·e, bras le long du corps, yeux fermés. Laisse-toi fondre comme un chat au soleil." },
      ],
    },
    {
      id: "renfo", name: "Renfo tranquille", emoji: "💪", level: "Tranquille",
      desc: "Deux tours de 5 exercices sans matériel, 40 secondes chacun, avec des pauses.",
      steps: (() => {
        const tour = [
          { n: "Squats", s: 40, e: "🪑", tip: "Comme pour t'asseoir sur une chaise, puis remonte. Va aussi bas que c'est confortable." },
          rest(),
          { n: "Pompes contre un mur", s: 40, e: "🧱", tip: "Mains sur le mur à hauteur d'épaules, plie les bras, repousse. Corps bien droit." },
          rest(),
          { n: "Pont fessier", s: 40, e: "🌉", tip: "Sur le dos, pieds au sol, monte le bassin en serrant les fessiers, puis redescends." },
          rest(),
          { n: "Gainage sur les genoux", s: 30, e: "🪵", tip: "Sur les avant-bras et les genoux, le dos tout plat. Respire !" },
          rest(),
          { n: "Fentes alternées", s: 40, e: "🦵", tip: "Un grand pas en avant, descends doucement, reviens. On alterne les jambes." },
          rest(),
        ];
        return [
          { n: "Marche sur place", s: 60, e: "🚶", tip: "On chauffe le corps doucement, bras qui balancent." },
          { n: "Moulins avec les bras", s: 30, e: "🌀", tip: "De grands cercles avec les bras tendus." },
          ...tour.map((x) => ({ ...x, round: 1 })),
          ...tour.map((x) => ({ ...x, round: 2 })),
          { n: "Étirements", s: 60, e: "🌿", tip: "Étire doucement les cuisses, les bras et le dos. Bravo, c'est presque fini." },
        ];
      })(),
    },
    {
      id: "cardio", name: "Cardio doux", emoji: "💃", level: "Un peu plus",
      desc: "Pour faire monter le cœur sans sauter (parfait en appartement).",
      steps: (() => {
        const tour = [
          { n: "Montées de genoux", s: 40, e: "🦩", tip: "Monte les genoux l'un après l'autre, à ton rythme." },
          rest(),
          { n: "Jumping jacks sans saut", s: 40, e: "⭐", tip: "Un pied sur le côté en montant les bras, puis l'autre." },
          rest(),
          { n: "Boxe dans le vide", s: 40, e: "🥊", tip: "Petits coups de poing devant toi, genoux souples." },
          rest(),
          { n: "Talons-fesses", s: 40, e: "🏃", tip: "Ramène les talons vers les fesses en marchant sur place." },
          rest(),
          { n: "Pas chassés", s: 40, e: "💃", tip: "Deux pas à droite, deux pas à gauche, comme une petite danse." },
          rest(),
        ];
        return [
          { n: "Marche sur place", s: 60, e: "🚶", tip: "On réveille les jambes tout doucement." },
          ...tour.map((x) => ({ ...x, round: 1 })),
          ...tour.map((x) => ({ ...x, round: 2 })),
          { n: "Retour au calme", s: 60, e: "🌙", tip: "Marche lentement et respire profondément." },
        ];
      })(),
    },
  ];
  const totalOf = (sess) => sess.steps.reduce((t, x) => t + x.s, 0);

  const KINDS = [
    ["marche", "🚶", "Marche"], ["course", "🏃", "Course"], ["velo", "🚴", "Vélo"], ["natation", "🏊", "Natation"],
    ["yoga", "🧘", "Yoga"], ["renfo", "💪", "Renfo"], ["danse", "💃", "Danse"], ["autre", "✨", "Autre"],
  ];
  const kindInfo = (k) => KINDS.find((x) => x[0] === k) || KINDS[KINDS.length - 1];

  // ---------- Données ----------
  const KEY = "ronrondex-sport";
  function load() {
    try {
      const d = JSON.parse(localStorage.getItem(KEY));
      if (d && Array.isArray(d.log)) return { goal: Number(d.goal) || 3, log: d.log };
    } catch (_) { /* rien */ }
    return { goal: 3, log: [] };
  }
  let data = load();
  const save = () => localStorage.setItem(KEY, JSON.stringify(data));
  const uid = () => (crypto.randomUUID && crypto.randomUUID()) || Date.now() + "-" + Math.random();
  const iso = (d) => d.toLocaleDateString("sv-SE");
  function addLog(entry) {
    data.log.push({ id: uid(), created: Date.now(), ...entry });
    save();
    render();
  }

  // ---------- Calculs de la semaine ----------
  function weekStart(d = new Date()) {
    const x = new Date(d.getFullYear(), d.getMonth(), d.getDate());
    x.setDate(x.getDate() - ((x.getDay() + 6) % 7)); // lundi
    return x;
  }
  function streak() {
    const days = new Set(data.log.map((l) => l.date));
    const d = new Date();
    if (!days.has(iso(d))) d.setDate(d.getDate() - 1); // aujourd'hui pas encore fait : on part d'hier
    let n = 0;
    while (days.has(iso(d))) { n++; d.setDate(d.getDate() - 1); }
    return n;
  }

  const CHEERS_START = [
    "Une petite séance aujourd'hui ? Même 6 minutes, ça compte.",
    "Pas besoin d'aller vite. On bouge juste un peu, comme un chat qui s'étire.",
    "Et si on allait marcher pour trouver de nouveaux chats ?",
  ];
  const CHEERS_GOING = [
    "Tu avances tranquillement, c'est parfait.",
    "Chaque petit mouvement compte. Continue comme ça 🌿",
    "Ton corps te dit merci.",
  ];
  const CHEERS_DONE = [
    "Objectif de la semaine atteint ! Tu peux être fier·e 🌟",
    "Semaine réussie. Le reste, c'est du bonus ✨",
  ];
  const pick = (a) => a[new Date().getDate() % a.length];

  // ---------- Affichage ----------
  function render() {
    const start = weekStart();
    const startIso = iso(start);
    const week = data.log.filter((l) => l.date >= startIso);
    const count = week.length;
    const minutes = week.reduce((t, l) => t + (Number(l.minutes) || 0), 0);
    const pct = Math.min(100, Math.round((count / data.goal) * 100));

    const ring = $("#week-ring");
    ring.style.setProperty("--p", pct);
    ring.style.setProperty("--c", pct >= 100 ? "var(--gold)" : "var(--accent)");
    $("#week-pct").textContent = pct + " %";
    $("#week-text").textContent = `${count} / ${data.goal} séance${data.goal > 1 ? "s" : ""}`;
    $("#week-min").textContent = `${minutes} min de mouvement`;
    const st = streak();
    $("#streak").textContent = st ? `🔥 ${st} jour${st > 1 ? "s" : ""} d'affilée` : "";
    $("#goal-val").textContent = data.goal;
    $("#cheer").textContent = pct >= 100 ? pick(CHEERS_DONE) : count ? pick(CHEERS_GOING) : pick(CHEERS_START);

    // Les 7 jours de la semaine, en petits cercles
    const todayIso = iso(new Date());
    const dots = [];
    for (let i = 0; i < 7; i++) {
      const d = new Date(start);
      d.setDate(start.getDate() + i);
      const di = iso(d);
      const n = week.filter((l) => l.date === di).length;
      const el = document.createElement("div");
      el.className = "day" + (n ? " done" : "") + (di === todayIso ? " today" : "");
      el.innerHTML = `<span class="dot"></span><small></small>`;
      el.querySelector(".dot").textContent = n ? "✓" : "";
      el.querySelector("small").textContent = "LMMJVSD"[i];
      el.setAttribute("aria-label", d.toLocaleDateString("fr-FR", { weekday: "long" }) + (n ? " : fait" : ""));
      dots.push(el);
    }
    $("#week-dots").replaceChildren(...dots);

    // Séances
    $("#sessions").replaceChildren(...SESSIONS.map((sess) => {
      const b = document.createElement("button");
      b.className = "session";
      b.innerHTML = `<span class="s-emoji"></span><span class="s-body"><b></b><span class="s-desc"></span>
        <span class="s-meta"><span class="s-time"></span><span class="s-level"></span></span></span><span class="s-go" aria-hidden="true">▶</span>`;
      b.querySelector(".s-emoji").textContent = sess.emoji;
      b.querySelector("b").textContent = sess.name;
      b.querySelector(".s-desc").textContent = sess.desc;
      b.querySelector(".s-time").textContent = `⏱ ${Math.round(totalOf(sess) / 60)} min`;
      b.querySelector(".s-level").textContent = sess.level;
      b.dataset.level = sess.level;
      b.addEventListener("click", () => startSession(sess));
      return b;
    }));

    // Historique
    const items = [...data.log].sort((a, b) => b.date.localeCompare(a.date) || b.created - a.created).slice(0, 20);
    const hist = $("#history");
    if (!items.length) {
      const p = document.createElement("p");
      p.className = "history-empty";
      p.textContent = "Rien pour l'instant. Lance une séance ou note une activité.";
      hist.replaceChildren(p);
    } else {
      hist.replaceChildren(...items.map((l) => {
        const row = document.createElement("div");
        row.className = "h-row";
        row.innerHTML = `<span class="h-emoji"></span><span class="h-body"><b></b><small></small></span><span class="h-min"></span>
          <button class="h-del" aria-label="Supprimer">✕</button>`;
        row.querySelector(".h-emoji").textContent = l.emoji || kindInfo(l.kind)[1];
        row.querySelector("b").textContent = l.name;
        row.querySelector("small").textContent = new Date(l.date + "T12:00:00").toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long" });
        row.querySelector(".h-min").textContent = l.minutes + " min";
        row.querySelector(".h-del").addEventListener("click", () => {
          if (!confirm(`Supprimer « ${l.name} » ?`)) return;
          data.log = data.log.filter((x) => x.id !== l.id);
          save();
          render();
        });
        return row;
      }));
    }
  }

  $("#goal-minus").addEventListener("click", () => { data.goal = Math.max(1, data.goal - 1); save(); render(); });
  $("#goal-plus").addEventListener("click", () => { data.goal = Math.min(14, data.goal + 1); save(); render(); });

  // ---------- Navigation Dex / Sport ----------
  function showView(v) {
    $("#view-dex").hidden = v !== "dex";
    $("#view-sport").hidden = v !== "sport";
    document.querySelectorAll(".nav-btn").forEach((b) => {
      const on = b.dataset.view === v;
      b.classList.toggle("active", on);
      if (on) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current");
    });
    $(".sub").textContent = v === "sport" ? "bouger tout en douceur" : "chats & endroits merveilleux";
    if (v === "sport") render();
    window.scrollTo({ top: 0 });
    try { sessionStorage.setItem("ronrondex-view", v); } catch (_) { /* rien */ }
  }
  document.querySelectorAll(".nav-btn").forEach((b) => b.addEventListener("click", () => showView(b.dataset.view)));

  // ---------- Lecteur de séance ----------
  const player = $("#player");
  let run = null; // { sess, i, left (ms), endAt, paused, done, startedAt, spent (ms) }
  let timer = null;
  let wake = null;
  let audio = null;

  const fmt = (ms) => {
    const t = Math.max(0, Math.ceil(ms / 1000));
    return Math.floor(t / 60) + ":" + String(t % 60).padStart(2, "0");
  };
  const voiceOn = () => $("#pl-voice").checked;
  function say(text) {
    if (!voiceOn() || !("speechSynthesis" in window)) return;
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = "fr-FR";
    u.rate = 0.95;
    speechSynthesis.speak(u);
  }
  function beep(freq = 660, dur = 0.12) {
    if (!voiceOn()) return;
    try {
      audio = audio || new (window.AudioContext || window.webkitAudioContext)();
      const o = audio.createOscillator();
      const g = audio.createGain();
      o.frequency.value = freq;
      g.gain.setValueAtTime(0.0001, audio.currentTime);
      g.gain.exponentialRampToValueAtTime(0.15, audio.currentTime + 0.02);
      g.gain.exponentialRampToValueAtTime(0.0001, audio.currentTime + dur);
      o.connect(g).connect(audio.destination);
      o.start();
      o.stop(audio.currentTime + dur + 0.02);
    } catch (_) { /* pas de son */ }
  }
  async function keepAwake(on) {
    try {
      if (on && "wakeLock" in navigator && !wake) {
        wake = await navigator.wakeLock.request("screen");
        wake.addEventListener("release", () => { wake = null; });
      } else if (!on && wake) {
        await wake.release();
        wake = null;
      }
    } catch (_) { /* tant pis */ }
  }

  function startSession(sess) {
    run = { sess, i: 0, paused: false, done: false, spent: 0, lastTick: Date.now() };
    $("#pl-title").textContent = `${sess.emoji} ${sess.name}`;
    $("#pl-run").hidden = false;
    $("#pl-done").hidden = true;
    player.showModal();
    goStep(0);
    clearInterval(timer);
    timer = setInterval(tick, 200);
    keepAwake(true);
  }

  function goStep(i) {
    const steps = run.sess.steps;
    run.i = Math.max(0, Math.min(steps.length - 1, i));
    const st = steps[run.i];
    run.left = st.s * 1000;
    run.lastBeep = null;
    const next = steps[run.i + 1];
    $("#pl-count").textContent = `Étape ${run.i + 1} / ${steps.length}` + (st.round ? ` · tour ${st.round}` : "");
    $("#pl-emoji").textContent = st.e;
    $("#pl-step").textContent = st.n;
    $("#pl-tip").textContent = st.tip;
    $("#pl-next").textContent = next ? `Ensuite : ${next.e} ${next.n}` : "Dernière étape, tu y es presque !";
    $("#pl-ring").classList.toggle("rest", !!st.rest);
    paintTime();
    say(st.rest ? `Pause. ${next ? "Ensuite : " + next.n : ""}` : `${st.n}. ${st.s >= 60 ? Math.round(st.s / 60) + " minute" + (st.s >= 120 ? "s" : "") : st.s + " secondes"}.`);
    if (navigator.vibrate) navigator.vibrate(st.rest ? 60 : [80, 60, 80]);
  }

  function paintTime() {
    const st = run.sess.steps[run.i];
    const done = 1 - run.left / (st.s * 1000);
    $("#pl-fill").style.strokeDasharray = `${(done * 100).toFixed(2)} 100`;
    $("#pl-time").textContent = fmt(run.left);
    $("#pl-play").textContent = run.paused ? "▶" : "⏸";
    $("#pl-play").setAttribute("aria-label", run.paused ? "Reprendre" : "Pause");
    player.classList.toggle("paused", run.paused);
  }

  function tick() {
    if (!run || run.done) return;
    const now = Date.now();
    const dt = now - run.lastTick;
    run.lastTick = now;
    if (run.paused) return;
    run.left -= dt;
    run.spent += dt;
    const sec = Math.ceil(run.left / 1000);
    if (sec <= 3 && sec >= 1 && run.lastBeep !== sec) { run.lastBeep = sec; beep(520); }
    if (run.left <= 0) {
      if (run.i >= run.sess.steps.length - 1) return finish();
      beep(880, 0.2);
      goStep(run.i + 1);
      return;
    }
    paintTime();
  }

  function finish() {
    run.done = true;
    clearInterval(timer);
    keepAwake(false);
    const minutes = Math.max(1, Math.round(run.spent / 60000));
    addLog({ date: iso(new Date()), kind: run.sess.id, name: run.sess.name, emoji: run.sess.emoji, minutes });
    $("#pl-run").hidden = true;
    $("#pl-done").hidden = false;
    $("#pl-done-text").textContent = `${run.sess.name} terminée : ${minutes} min de mouvement. ${run.sess.outdoor ? "Tu as croisé de jolies choses en route ?" : "Ton corps te dit merci."}`;
    say("Bravo, séance terminée !");
    if (navigator.vibrate) navigator.vibrate([100, 80, 100, 80, 200]);
    if (R()) R().sparkle();
  }

  function stopEarly() {
    if (!run || run.done) return player.close();
    const was = run.paused;
    run.paused = true;
    paintTime();
    const minutes = Math.round(run.spent / 60000);
    const msg = minutes >= 1
      ? `Arrêter la séance ? Tes ${minutes} min seront comptées quand même.`
      : "Arrêter la séance ?";
    if (!confirm(msg)) { run.paused = was; run.lastTick = Date.now(); paintTime(); return; }
    if (minutes >= 1) addLog({ date: iso(new Date()), kind: run.sess.id, name: run.sess.name + " (en partie)", emoji: run.sess.emoji, minutes });
    run.done = true;
    player.close();
    if (minutes >= 1 && R()) R().toast(`${minutes} min comptées, bien joué 🌿`);
  }

  $("#pl-play").addEventListener("click", () => {
    if (!run) return;
    run.paused = !run.paused;
    run.lastTick = Date.now();
    if (audio && audio.state === "suspended") audio.resume();
    paintTime();
    say(run.paused ? "Pause" : "C'est reparti");
  });
  $("#pl-skip").addEventListener("click", () => {
    if (!run) return;
    if (run.i >= run.sess.steps.length - 1) return finish();
    goStep(run.i + 1);
  });
  $("#pl-prev").addEventListener("click", () => { if (run) goStep(run.i - 1); });
  $("#pl-close").addEventListener("click", stopEarly);
  player.addEventListener("cancel", (ev) => { ev.preventDefault(); stopEarly(); });
  player.addEventListener("close", () => {
    clearInterval(timer);
    keepAwake(false);
    if ("speechSynthesis" in window) speechSynthesis.cancel();
  });
  $("#pl-finish").addEventListener("click", () => player.close());
  $("#pl-find").addEventListener("click", () => {
    player.close();
    showView("dex");
    if (R()) R().openEdit(null);
  });
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible" && run && !run.done && !run.paused) keepAwake(true);
  });

  // ---------- Noter une activité ----------
  const logDlg = $("#log-dlg");
  let logKind = "marche";
  $("#log-kinds").replaceChildren(...KINDS.map(([k, e, label]) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "chip";
    b.setAttribute("role", "radio");
    b.dataset.kind = k;
    b.textContent = `${e} ${label}`;
    b.addEventListener("click", () => { logKind = k; paintKinds(); });
    return b;
  }));
  function paintKinds() {
    document.querySelectorAll("#log-kinds .chip").forEach((c) => {
      const on = c.dataset.kind === logKind;
      c.classList.toggle("on", on);
      c.setAttribute("aria-checked", on);
    });
  }
  $("#log-presets").replaceChildren(...[10, 20, 30, 45, 60].map((m) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "chip";
    b.textContent = m + " min";
    b.addEventListener("click", () => { $("#log-min").value = m; });
    return b;
  }));
  $("#log-open").addEventListener("click", () => {
    logKind = "marche";
    paintKinds();
    $("#log-min").value = 20;
    $("#log-date").value = iso(new Date());
    logDlg.showModal();
  });
  logDlg.addEventListener("click", (ev) => {
    if (ev.target === logDlg || ev.target.closest("[data-close]")) logDlg.close();
  });
  $("#log-form").addEventListener("submit", (ev) => {
    ev.preventDefault();
    const minutes = Math.max(1, Math.min(600, Math.round(Number($("#log-min").value) || 0)));
    const [, e, label] = kindInfo(logKind);
    addLog({ date: $("#log-date").value || iso(new Date()), kind: logKind, name: label, emoji: e, minutes });
    logDlg.close();
    if (R()) R().toast(`${e} ${label} · ${minutes} min, c'est noté !`);
  });

  // ---------- Pour la sauvegarde (app.js) ----------
  window.RonrondexSport = {
    data: () => data,
    merge(other) {
      if (!other || !Array.isArray(other.log)) return 0;
      const known = new Set(data.log.map((l) => l.id));
      const wasEmpty = data.log.length === 0;
      let n = 0;
      for (const l of other.log) {
        if (!l || known.has(l.id) || !/^\d{4}-\d{2}-\d{2}$/.test(String(l.date))) continue;
        data.log.push({
          id: String(l.id), date: l.date, created: Number(l.created) || Date.now(),
          kind: String(l.kind || "autre").slice(0, 20), name: String(l.name || "Activité").slice(0, 60),
          emoji: String(l.emoji || "✨").slice(0, 4), minutes: Math.max(1, Math.min(600, Math.round(Number(l.minutes) || 1))),
        });
        n++;
      }
      if (Number(other.goal) >= 1 && Number(other.goal) <= 14 && wasEmpty) data.goal = Number(other.goal);
      save();
      render();
      return n;
    },
  };

  render();
  try { if (sessionStorage.getItem("ronrondex-view") === "sport") showView("sport"); } catch (_) { /* rien */ }
})();
