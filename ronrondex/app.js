/* Ronrondex — un pokédex tout doux de chats et d'endroits merveilleux.
   Tout reste sur l'appareil (IndexedDB). Aucune donnée n'est envoyée. */
(() => {
  "use strict";

  // ---------- Paliers du pourcentage ----------
  const TIERS = [
    { min: 95, label: "Légendaire ✨" },
    { min: 80, label: "Merveilleux" },
    { min: 60, label: "Superbe" },
    { min: 40, label: "Joli" },
    { min: 20, label: "Mignon" },
    { min: 0, label: "Tout doux" },
  ];
  const tierOf = (s) => TIERS.find((t) => s >= t.min).label;
  const MOODS = [[95, "🌟"], [80, "😍"], [60, "🥰"], [40, "😊"], [20, "🙂"], [0, "😌"]];
  const moodOf = (s) => MOODS.find(([m]) => s >= m)[1];
  // Couleurs douces : lavande (0 %) → mauve → corail → or (100 %)
  const colorOf = (s) => `hsl(${Math.round(230 + s * 1.7) % 360} ${40 + s * 0.15}% ${54 - s * 0.06}%)`;
  const KIND = { chat: { emoji: "🐈", label: "Chat" }, lieu: { emoji: "🌿", label: "Endroit" } };

  // ---------- Base locale ----------
  const DB_NAME = "ronrondex";
  const STORE = "entries";
  let dbp = null;
  function db() {
    if (!dbp) {
      dbp = new Promise((resolve, reject) => {
        const req = indexedDB.open(DB_NAME, 1);
        req.onupgradeneeded = () => req.result.createObjectStore(STORE, { keyPath: "id" });
        req.onsuccess = () => resolve(req.result);
        req.onerror = () => reject(req.error);
      });
    }
    return dbp;
  }
  async function tx(mode, fn) {
    const d = await db();
    return new Promise((resolve, reject) => {
      const t = d.transaction(STORE, mode);
      const store = t.objectStore(STORE);
      const out = fn(store);
      t.oncomplete = () => resolve(out && "result" in out ? out.result : undefined);
      t.onerror = () => reject(t.error);
      t.onabort = () => reject(t.error || new Error("Transaction annulée"));
    });
  }
  const getAll = () => tx("readonly", (s) => s.getAll());
  const put = (e) => tx("readwrite", (s) => s.put(e));
  const del = (id) => tx("readwrite", (s) => s.delete(id));

  // ---------- Photos ----------
  async function loadBitmap(file) {
    if ("createImageBitmap" in window) {
      try { return await createImageBitmap(file, { imageOrientation: "from-image" }); } catch (_) { /* repli */ }
    }
    const url = URL.createObjectURL(file);
    try {
      const img = new Image();
      img.src = url;
      await img.decode();
      return img;
    } finally {
      URL.revokeObjectURL(url);
    }
  }
  function shrink(src, max, quality) {
    const w = src.width, h = src.height;
    const k = Math.min(1, max / Math.max(w, h));
    const c = document.createElement("canvas");
    c.width = Math.round(w * k);
    c.height = Math.round(h * k);
    c.getContext("2d").drawImage(src, 0, 0, c.width, c.height);
    return new Promise((res, rej) => c.toBlob((b) => (b ? res(b) : rej(new Error("Photo illisible"))), "image/jpeg", quality));
  }
  async function processPhoto(file) {
    const bmp = await loadBitmap(file);
    const [photo, thumb] = await Promise.all([shrink(bmp, 1600, 0.86), shrink(bmp, 480, 0.8)]);
    if (bmp.close) bmp.close();
    return { photo, thumb };
  }

  // ---------- État ----------
  let entries = [];
  let filter = "tout";
  let editing = null;      // entrée en cours de modification (ou null)
  let pending = null;      // { photo, thumb } choisis dans le formulaire
  let current = null;      // entrée affichée dans la fiche
  const urls = new Map();  // cache d'URL des miniatures

  const $ = (sel) => document.querySelector(sel);
  const grid = $("#grid");

  function thumbUrl(e) {
    const key = e.id + ":" + e.updated;
    if (!urls.has(key)) urls.set(key, URL.createObjectURL(e.thumb));
    return urls.get(key);
  }
  const pad = (n) => "#" + String(n).padStart(3, "0");
  const fmtDate = (d) => (d ? new Date(d + "T12:00:00").toLocaleDateString("fr-FR", { day: "numeric", month: "long", year: "numeric" }) : "");

  // ---------- Affichage ----------
  function render() {
    const q = $("#search").value.trim().toLowerCase();
    const sort = $("#sort").value;
    let list = entries.filter((e) => filter === "tout" || e.kind === filter);
    if (q) list = list.filter((e) => [e.name, e.where, e.note].join(" ").toLowerCase().includes(q));
    const by = {
      num: (a, b) => a.num - b.num,
      "score-desc": (a, b) => b.score - a.score || a.num - b.num,
      "score-asc": (a, b) => a.score - b.score || a.num - b.num,
      recent: (a, b) => (b.date || "").localeCompare(a.date || "") || b.created - a.created,
    }[sort];
    list.sort(by);

    grid.replaceChildren(...list.map((e, i) => {
      const card = document.createElement("button");
      card.className = "card" + (e.score >= 95 ? " legend" : "");
      card.style.setProperty("--c", colorOf(e.score));
      card.style.setProperty("--p", e.score);
      card.style.setProperty("--tilt", ((e.num * 37) % 5 - 2) * 0.55 + "deg");
      card.style.animationDelay = Math.min(i * 35, 420) + "ms";
      card.setAttribute("aria-label", `${pad(e.num)} ${e.name}, ${e.score} %, ${tierOf(e.score)}`);
      card.innerHTML = `
        <div class="frame">
          <img class="pic" alt="" loading="lazy">
          <span class="num"></span>
          <span class="gauge"><span></span></span>
        </div>
        <div class="cap">
          <div class="name"></div>
          <div class="tier-line"><span class="k"></span><span class="t"></span></div>
        </div>`;
      card.querySelector(".pic").src = thumbUrl(e);
      card.querySelector(".num").textContent = pad(e.num);
      card.querySelector(".gauge span").textContent = e.score;
      card.querySelector(".name").textContent = e.name;
      card.querySelector(".k").textContent = KIND[e.kind].emoji;
      card.querySelector(".t").textContent = tierOf(e.score);
      card.addEventListener("click", () => openDetail(e));
      return card;
    }));

    $("#empty").hidden = entries.length > 0;
    $("#no-result").hidden = !(entries.length > 0 && list.length === 0);
    for (const k of ["tout", "chat", "lieu"]) {
      $(`[data-count="${k}"]`).textContent = k === "tout" ? entries.length : entries.filter((e) => e.kind === k).length;
    }
    $("#stats").hidden = entries.length === 0;
    if (entries.length) {
      const avg = Math.round(entries.reduce((s, e) => s + e.score, 0) / entries.length);
      $("#st-count").textContent = entries.length;
      $("#st-count").nextElementSibling.textContent = entries.length > 1 ? "trouvailles" : "trouvaille";
      $("#st-avg").textContent = avg + " %";
      const leg = entries.filter((e) => e.score >= 95).length;
      $("#st-legend").textContent = leg;
      $("#st-legend").nextElementSibling.textContent = leg > 1 ? "légendaires" : "légendaire";
    }
  }

  async function reload() {
    entries = await getAll();
    render();
  }

  // ---------- Formulaire ----------
  const editDlg = $("#edit");
  const scoreIn = $("#f-score");
  const dial = $("#dial");

  function paintScore() {
    const s = Number(scoreIn.value);
    const box = scoreIn.closest(".score-field");
    box.style.setProperty("--c", colorOf(s));
    $("#dial-fill").style.strokeDasharray = `${s} 100`;
    const a = (s / 100) * 2 * Math.PI - Math.PI / 2;
    $("#dial-knob").setAttribute("cx", (110 + 92 * Math.cos(a)).toFixed(1));
    $("#dial-knob").setAttribute("cy", (110 + 92 * Math.sin(a)).toFixed(1));
    dial.setAttribute("aria-valuenow", s);
    dial.setAttribute("aria-valuetext", `${s} %, ${tierOf(s)}`);
    $("#f-score-out").textContent = s + " %";
    $("#f-tier").textContent = tierOf(s);
    const mood = $("#f-mood");
    if (mood.textContent !== moodOf(s)) {
      mood.textContent = moodOf(s);
      mood.classList.remove("pop"); void mood.offsetWidth; mood.classList.add("pop");
    }
  }

  function setPreview(blob) {
    const img = $("#photo-preview");
    if (img.dataset.url) URL.revokeObjectURL(img.dataset.url);
    if (blob) {
      img.dataset.url = URL.createObjectURL(blob);
      img.src = img.dataset.url;
      img.hidden = false;
    } else {
      delete img.dataset.url;
      img.removeAttribute("src");
      img.hidden = true;
    }
    $("#photo-pick").classList.toggle("has-photo", !!blob);
  }

  function openEdit(entry) {
    editing = entry || null;
    pending = null;
    $("#edit-form").reset();
    $("#edit-error").hidden = true;
    $("#edit-title").textContent = entry ? "Modifier " + pad(entry.num) : "Nouvelle trouvaille";
    $("#save-btn").textContent = entry ? "Enregistrer" : "Ranger dans le dex";
    const kind = entry ? entry.kind : (filter === "lieu" ? "lieu" : "chat");
    document.querySelector(`input[name=kind][value=${kind}]`).checked = true;
    $("#f-name").value = entry ? entry.name : "";
    scoreIn.value = entry ? entry.score : 50;
    $("#f-where").value = entry ? entry.where || "" : "";
    $("#f-date").value = entry ? entry.date || "" : new Date().toLocaleDateString("sv-SE");
    $("#f-note").value = entry ? entry.note || "" : "";
    setPreview(entry ? entry.photo : null);
    paintScore();
    editDlg.showModal();
  }

  $("#photo-input").addEventListener("change", async (ev) => {
    const file = ev.target.files && ev.target.files[0];
    if (!file) return;
    $("#photo-hint").textContent = "…";
    try {
      pending = await processPhoto(file);
      setPreview(pending.photo);
      $("#edit-error").hidden = true;
    } catch (err) {
      showError("Cette photo n'a pas pu être lue. Essaie une autre image.");
    } finally {
      $("#photo-hint").innerHTML = "📷<br>Prendre ou choisir une photo";
      ev.target.value = "";
    }
  });

  function showError(msg) {
    const el = $("#edit-error");
    el.textContent = msg;
    el.hidden = false;
  }

  // Cadran rond : on fait tourner le doigt autour du cercle
  function setScore(v) {
    const s = Math.max(0, Math.min(100, Math.round(v)));
    if (String(s) === scoreIn.value) return;
    scoreIn.value = s;
    paintScore();
    if (navigator.vibrate && s % 10 === 0) navigator.vibrate(4);
  }
  function scoreFromPointer(ev) {
    const r = dial.getBoundingClientRect();
    const x = ev.clientX - (r.left + r.width / 2);
    const y = ev.clientY - (r.top + r.height / 2);
    let deg = (Math.atan2(y, x) * 180) / Math.PI + 90; // 0° en haut, sens des aiguilles
    if (deg < 0) deg += 360;
    let v = (deg / 360) * 100;
    const prev = Number(scoreIn.value);
    // Pas de saut de 100 à 0 (ou l'inverse) en passant par le haut du cercle
    if (prev > 75 && v < 25) v = 100;
    else if (prev < 25 && v > 75) v = 0;
    setScore(v);
  }
  dial.addEventListener("pointerdown", (ev) => {
    dial.setPointerCapture(ev.pointerId);
    dial.classList.add("dragging");
    scoreFromPointer(ev);
  });
  dial.addEventListener("pointermove", (ev) => { if (dial.hasPointerCapture(ev.pointerId)) scoreFromPointer(ev); });
  const endDrag = () => dial.classList.remove("dragging");
  dial.addEventListener("pointerup", endDrag);
  dial.addEventListener("pointercancel", endDrag);
  dial.addEventListener("keydown", (ev) => {
    const s = Number(scoreIn.value);
    const step = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1, PageUp: 10, PageDown: -10 }[ev.key];
    if (step) { ev.preventDefault(); setScore(s + step); }
    else if (ev.key === "Home") { ev.preventDefault(); setScore(0); }
    else if (ev.key === "End") { ev.preventDefault(); setScore(100); }
  });
  // Boutons − / + (appui long = défile)
  for (const [id, d] of [["#f-minus", -1], ["#f-plus", 1]]) {
    const btn = $(id);
    let hold, rep;
    const stop = () => { clearTimeout(hold); clearInterval(rep); };
    btn.addEventListener("pointerdown", () => {
      setScore(Number(scoreIn.value) + d);
      hold = setTimeout(() => { rep = setInterval(() => setScore(Number(scoreIn.value) + d), 70); }, 380);
    });
    for (const e of ["pointerup", "pointerleave", "pointercancel"]) btn.addEventListener(e, stop);
    btn.addEventListener("keydown", (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); setScore(Number(scoreIn.value) + d); } });
  }

  $("#edit-form").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const name = $("#f-name").value.trim();
    const photo = pending ? pending.photo : editing && editing.photo;
    const thumb = pending ? pending.thumb : editing && editing.thumb;
    if (!photo) return showError("Il manque la photo 📷");
    if (!name) return showError("Donne-lui un petit nom.");
    const now = Date.now();
    const entry = {
      ...(editing || { id: (crypto.randomUUID && crypto.randomUUID()) || String(now) + Math.random(), created: now,
        num: entries.reduce((m, e) => Math.max(m, e.num), 0) + 1 }),
      kind: document.querySelector("input[name=kind]:checked").value,
      name,
      score: Math.max(0, Math.min(100, Math.round(Number(scoreIn.value)))),
      where: $("#f-where").value.trim(),
      date: $("#f-date").value,
      note: $("#f-note").value.trim(),
      photo, thumb, updated: now,
    };
    $("#save-btn").disabled = true;
    try {
      await put(entry);
      editDlg.close();
      await reload();
      toast(editing ? "Fiche mise à jour" : `${pad(entry.num)} ${entry.name} rejoint le dex · ${entry.score} %`);
      if (entry.score >= 95 && (!editing || editing.score < 95)) sparkle();
      if (current && current.id === entry.id) openDetail(entry);
    } catch (err) {
      showError(err && err.name === "QuotaExceededError" ? "Le téléphone manque de place pour cette photo." : "Impossible d'enregistrer : " + (err && err.message));
    } finally {
      $("#save-btn").disabled = false;
    }
  });

  // ---------- Fiche ----------
  const detailDlg = $("#detail");
  function openDetail(e) {
    current = e;
    const img = $("#d-photo");
    if (img.dataset.url) URL.revokeObjectURL(img.dataset.url);
    img.dataset.url = URL.createObjectURL(e.photo);
    img.src = img.dataset.url;
    img.alt = e.name;
    $("#d-num").textContent = `${pad(e.num)} · ${KIND[e.kind].emoji} ${KIND[e.kind].label}`;
    detailDlg.classList.toggle("legend", e.score >= 95);
    $("#d-name").textContent = e.name;
    $("#d-meta").textContent = [e.where, fmtDate(e.date)].filter(Boolean).join(" · ");
    const ring = $("#d-ring");
    ring.style.setProperty("--c", colorOf(e.score));
    ring.style.setProperty("--p", e.score);
    $("#d-score").textContent = e.score + " %";
    const tier = $("#d-tier");
    tier.style.setProperty("--c", colorOf(e.score));
    tier.textContent = moodOf(e.score) + " " + tierOf(e.score);
    $("#d-note").textContent = e.note || "";
    if (!detailDlg.open) detailDlg.showModal();
  }
  $("#d-edit").addEventListener("click", () => { detailDlg.close(); openEdit(current); });
  $("#d-delete").addEventListener("click", async () => {
    if (!current || !confirm(`Relâcher ${current.name} ? La fiche et sa photo seront effacées.`)) return;
    await del(current.id);
    detailDlg.close();
    current = null;
    await reload();
    toast("Fiche relâchée 🍃");
  });
  detailDlg.addEventListener("close", () => { current = null; });

  // Fermer les feuilles (bouton ✕ ou clic sur le fond)
  for (const dlg of [editDlg, detailDlg]) {
    dlg.addEventListener("click", (ev) => {
      if (ev.target === dlg || ev.target.closest("[data-close]")) dlg.close();
    });
  }

  // ---------- Barre d'outils ----------
  document.querySelectorAll(".tab").forEach((tab) => tab.addEventListener("click", () => {
    filter = tab.dataset.filter;
    document.querySelectorAll(".tab").forEach((t) => {
      t.classList.toggle("active", t === tab);
      t.setAttribute("aria-selected", t === tab);
    });
    render();
  }));
  $("#search").addEventListener("input", render);
  $("#sort").addEventListener("change", render);
  $("#add-btn").addEventListener("click", () => openEdit(null));
  $("#empty-add").addEventListener("click", () => openEdit(null));

  // ---------- Sauvegarde ----------
  const menu = $("#menu");
  $("#menu-btn").addEventListener("click", (ev) => { ev.stopPropagation(); menu.hidden = !menu.hidden; });
  document.addEventListener("click", (ev) => { if (!menu.contains(ev.target)) menu.hidden = true; });

  const toDataUrl = (blob) => new Promise((res, rej) => {
    const r = new FileReader();
    r.onload = () => res(r.result);
    r.onerror = () => rej(r.error);
    r.readAsDataURL(blob);
  });
  const fromDataUrl = async (url) => {
    if (typeof url !== "string" || !/^data:image\/(jpeg|png|webp);base64,/.test(url)) throw new Error("photo");
    return (await fetch(url)).blob();
  };

  $("#export-btn").addEventListener("click", async () => {
    menu.hidden = true;
    const hasSport = window.RonrondexSport && window.RonrondexSport.data().log.length;
    if (!entries.length && !hasSport) return toast("Rien à exporter pour l'instant");
    toast("Préparation de la sauvegarde…");
    const items = [];
    for (const e of entries) items.push({ ...e, photo: await toDataUrl(e.photo), thumb: await toDataUrl(e.thumb) });
    const sport = window.RonrondexSport ? window.RonrondexSport.data() : null;
    const blob = new Blob([JSON.stringify({ app: "ronrondex", version: 2, items, sport })], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `ronrondex-${new Date().toLocaleDateString("sv-SE")}.json`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    toast(`Sauvegarde de ${entries.length} fiche${entries.length > 1 ? "s" : ""} prête`);
  });

  $("#import-btn").addEventListener("click", () => { menu.hidden = true; $("#import-file").click(); });
  $("#import-file").addEventListener("change", async (ev) => {
    const file = ev.target.files && ev.target.files[0];
    ev.target.value = "";
    if (!file) return;
    try {
      const data = JSON.parse(await file.text());
      if (!data || data.app !== "ronrondex" || !Array.isArray(data.items)) throw new Error("format");
      const known = new Set(entries.map((e) => e.id));
      let next = entries.reduce((m, e) => Math.max(m, e.num), 0);
      const usedNums = new Set(entries.map((e) => e.num));
      let added = 0;
      for (const it of data.items) {
        if (!it || known.has(it.id) || !KIND[it.kind]) continue;
        const num = Number.isInteger(it.num) && !usedNums.has(it.num) ? it.num : ++next;
        usedNums.add(num);
        next = Math.max(next, num);
        await put({
          id: String(it.id), num, kind: it.kind,
          name: String(it.name || "Sans nom").slice(0, 60),
          score: Math.max(0, Math.min(100, Math.round(Number(it.score) || 0))),
          where: String(it.where || "").slice(0, 80), date: String(it.date || ""),
          note: String(it.note || "").slice(0, 500),
          created: Number(it.created) || Date.now(), updated: Date.now(),
          photo: await fromDataUrl(it.photo), thumb: await fromDataUrl(it.thumb),
        });
        added++;
      }
      await reload();
      const moves = data.sport && window.RonrondexSport ? window.RonrondexSport.merge(data.sport) : 0;
      const parts = [];
      if (added) parts.push(`${added} fiche${added > 1 ? "s" : ""}`);
      if (moves) parts.push(`${moves} activité${moves > 1 ? "s" : ""}`);
      toast(parts.length ? parts.join(" et ") + " importée" + (added + moves > 1 ? "s" : "") : "Tout était déjà dans le dex");
    } catch (_) {
      toast("Ce fichier n'est pas une sauvegarde Ronrondex");
    }
  });

  // ---------- Paillettes pour les légendaires ----------
  function sparkle() {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const box = document.createElement("div");
    box.className = "sparkles";
    box.setAttribute("aria-hidden", "true");
    for (let i = 0; i < 26; i++) {
      const s = document.createElement("i");
      s.textContent = ["✨", "⭐", "🌟", "·"][i % 4];
      s.style.left = 50 + (Math.random() - 0.5) * 70 + "%";
      s.style.setProperty("--dx", (Math.random() - 0.5) * 160 + "px");
      s.style.animationDelay = Math.random() * 300 + "ms";
      s.style.fontSize = 12 + Math.random() * 18 + "px";
      box.append(s);
    }
    document.body.append(box);
    setTimeout(() => box.remove(), 2200);
  }

  // ---------- Petit message ----------
  let toastTimer;
  function toast(msg) {
    const t = $("#toast");
    t.textContent = msg;
    t.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { t.hidden = true; }, 2600);
  }

  // ---------- Démarrage ----------
  if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {});
  if ("serviceWorker" in navigator && location.protocol !== "file:") {
    navigator.serviceWorker.register("sw.js").catch(() => {});
  }
  reload().catch(() => toast("Le stockage du navigateur est indisponible (navigation privée ?)"));

  // Partagé avec sport.js
  window.Ronrondex = { openEdit, toast, sparkle };
})();
