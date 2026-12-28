# Construye tu web (web/, lista para GitHub Pages) a partir de la de tu amigo, copiada tal cual en fuente/amigo/,
# y le pone encima lo tuyo. No toca web/hermano/ (esa la hace construir_hermano.py).
#   python3 herramientas/construir.py
# Lo tuyo (cada cambio comprueba que encaja; si su web cambia y uno deja de encajar, se para y dice cuál):
#  1. Logos que él no tiene: Alibaba y HEICO.
#  2. «Tu cartera hoy» (Resumen, PC, modo claro) en verde bosque en lugar de su negro verdoso.
#  3. Calendario: los dividendos que tu agente de los lunes encuentra anunciados (✓, su fecha e importe, y «En tu hoja: …»).
#     Y el cuadre: «Acciones de cobros previstos» cuenta las que tenías en la fecha de corte de cada dividendo anunciado.
#  4. sw.js (el modo sin conexión) no se mete con la app de tu hermano (…/cartera/hermano/).
#  5. Tu número de versión (VERSION, abajo): súbelo en cada cambio; el móvil se recarga solo cuando cambia version.txt.
#  6. Huellas de la política de seguridad (CSP) recalculadas y comprobación de que no se cuela ningún ID de script (AKfy…).
# Para traer una versión nueva de su web: copia sus archivos a fuente/amigo/ (ver CLAUDE.md), sube VERSION por encima de
# la suya y vuelve a construir.
import os, re, sys, shutil, hashlib, base64, json
VERSION = "v869"
R = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
A = os.path.join(R, "fuente", "amigo"); OUT = os.path.join(R, "web")
t = open(os.path.join(A, "index.html"), encoding="utf-8").read()

def cambia(viejo, nuevo, n=1, regex=False):
    global t
    k = len(re.findall(viejo, t)) if regex else t.count(viejo)
    if k != n: sys.exit(f"construir: no encaja ({k} coincidencias, se esperaban {n}): {viejo[:100]!r}")
    t = re.sub(viejo, nuevo, t) if regex else t.replace(viejo, nuevo)

# 1 · logos
m = re.search(r'(<script type="application/json" id="logos">)(.*?)(</script>)', t, re.S)
L = json.loads(m.group(2))
L.update({"T:HKG:9988": "logos/5d5ab05df713.webp", "R:T:HKG:9988": 2.0,
          "T:NYSE:HEI": "logos/3f22a666025e.webp", "R:T:NYSE:HEI": 1.488, "D:T:NYSE:HEI": 1})
t = t[:m.start(2)] + json.dumps(L, ensure_ascii=False, separators=(",", ":")) + t[m.end(2):]

# 2 · «Tu cartera hoy» en verde bosque (solo en claro; en oscuro, como la suya)
i = t.rindex("</style>")
t = t[:i] + '\n/* tuyo · «Tu cartera hoy» en verde bosque */\n:root[data-theme="light"] #v-resumen .zr .duo>#s-today{--h-bg:#2E4A3C;background:#2E4A3C!important}\n' + t[i:]

# 3 · calendario: dividendos anunciados (vienen del agente en «dividendos»: ex, pago, importe por acción y moneda)
cambia('\tconst calSanea = x => ({',
       '\t// tuyo · dividendos que la empresa ya ha anunciado (los busca tu agente): fecha de pago, ex-dividendo, importe por acción y moneda\n'
       '\tconst calDv = a => (Array.isArray(a) ? a.filter(x => x && typeof x === "object" && calF(x.pago) && isNum(x.importe) && x.importe > 0).slice(0, 12)\n'
       '\t\t.map(x => ({ pago: calF(x.pago), ex: calF(x.ex), importe: +x.importe, moneda: typeof x.moneda === "string" && /^[A-Za-z]{3}$/.test(x.moneda) ? x.moneda.toUpperCase() : "EUR" })) : []);\n'
       '\tconst calSanea = x => ({')
cambia(r'(hora: p\.hora === "antes de la apertura" \|\| p\.hora === "tras el cierre" \? p\.hora : ""\n\t+\})(\n\t+\};)',
       r'\1,\n\t\t\t\t\t\tdividendos: calDv(e.dividendos)\2', regex=True)
cambia(r'(\t+hora: e\.proximos\.hora)(\n\t+\}\)\n\t+\);)', r'\1,\n\t\t\t\t\tdv: e.dividendos || []\2', regex=True)
cambia('\t// todos los acontecimientos: resultados (últimos y próximos) y cobros',
'''\t// tuyo · las acciones con derecho a un dividendo: compradas antes de la fecha ex-dividendo y no vendidas antes de ella
\tconst calAcc = (d, t, ex) => sum((d.tx || []).filter(r => r.ticker === t && r.bd instanceof Date && day(r.bd) <= ex && !(r.sd && day(r.sd) <= ex)), r => r.shares || 0);
\t// tuyo · los cobros que quedan por venir: un dividendo anunciado por la empresa manda sobre el de tu hoja (el mismo pago si cae
\t// a ±45 días): su fecha y tu importe real = acciones que tendrás en la fecha ex-dividendo × importe por acción × cambio a euros
\tfunction calConf() {
\t\tconst hk = calKey(calHoy()), out = [], anun = [], fxs = DATA.fx || {};
\t\tCALT.forEach((c, t) => (c.dv || []).forEach(a => {
\t\t\tconst pg = calYmd(a.pago); if (!pg || calKey(pg) < hk) return;
\t\t\tconst ex = (a.ex && calYmd(a.ex)) || pg, fx = a.moneda === "EUR" ? 1 : fxs[a.moneda],
\t\t\t\tacc = calAcc(DATA, t, ex);
\t\t\tif (acc > 0) anun.push({ t, d: pg, v: isNum(fx) ? acc * a.importe * fx : null, ps: isNum(fx) ? a.importe * fx : null, usado: false });
\t\t}));
\t\t((DATA.dvm && DATA.dvm.pays) || []).forEach(p => {
\t\t\tif (!(p.d instanceof Date) || !isNum(p.v) || calKey(day(p.d)) < hk) return;
\t\t\tconst pd = day(p.d); let m = null;
\t\t\tanun.forEach(a => { if (!a.usado && a.t === p.t && Math.abs(a.d - pd) <= 45 * DIA_MS && (!m || Math.abs(a.d - pd) < Math.abs(m.d - pd))) m = a; });
\t\t\tif (!m) { out.push({ t: p.t, d: pd, v: p.v }); return; }
\t\t\tm.usado = true; // ¿ha cambiado el dividendo por acción? (los dos en euros, para que no cuente el cambio de divisa)
\t\t\tconst r = (DATA.dv || []).find(x => x.ticker === p.t && x.d instanceof Date && calKey(day(x.d)) === calKey(pd)), fh = r ? (r.cur === "EUR" ? 1 : fxs[r.cur]) : null,
\t\t\t\tph = r && isNum(r.dps) && isNum(fh) ? r.dps * fh : null;
\t\t\tout.push({ t: p.t, d: m.d, v: isNum(m.v) ? m.v : p.v, conf: true, hoja: p.v, hojaD: pd, sube: isNum(ph) && isNum(m.ps) && ph > 0 && Math.abs(m.ps / ph - 1) > 0.005 });
\t\t});
\t\tanun.filter(a => !a.usado && isNum(a.v)).forEach(a => out.push({ t: a.t, d: a.d, v: a.v, conf: true, nuevo: true }));
\t\treturn out;
\t}
\t// en un dividendo confirmado, lo que ponía tu hoja si no coincide (importe o fecha), o que no está en ella
\tconst calHojaT = e => {
\t\tif (!e.conf) return "";
\t\tif (e.nuevo) return "No está en tu hoja";
\t\tconst x = [];
\t\tif (e.sube && isNum(e.hoja)) x.push(eur(e.hoja, 2));
\t\tif (e.hojaD && calKey(e.hojaD) !== calKey(e.d)) x.push(`${e.hojaD.getDate()}/${e.hojaD.getMonth() + 1}`);
\t\treturn x.length ? "En tu hoja: " + x.join(" · ") : "";
\t};
\t// todos los acontecimientos: resultados (últimos y próximos) y cobros''')
cambia('''\t\t((DATA.dvm && DATA.dvm.pays) || []).forEach(p => {
\t\t\tif (p.d instanceof Date && isNum(p.v) && calKey(day(p.d)) >= hk)
\t\t\t\tev.push({ k: "d", d: day(p.d), t: p.t, n: nom(p.t), v: p.v, pf: true, ok: true, ya: false });
\t\t});''',
'''\t\tcalConf().forEach(p => ev.push({ k: "d", d: p.d, t: p.t, n: nom(p.t), v: p.v, pf: true, ok: true, ya: false, conf: p.conf, nuevo: p.nuevo, hoja: p.hoja, hojaD: p.hojaD, sube: p.sube }));''')
cambia('''\t\tconst cob = DATA.dv
\t\t\t.filter(r => r.d instanceof Date)
\t\t\t.map(r => ({ t: r.ticker, d: new Date(new Date(r.d).setHours(12, 0, 0, 0)), v: r.gross || 0, k: "c" }))
\t\t\t.filter(e => e.d >= ini && e.d <= fin);''',
'''\t\tconst hkC = calKey(calHoy()), cob = DATA.dv
\t\t\t.filter(r => r.d instanceof Date && calKey(day(r.d)) < hkC)
\t\t\t.map(r => ({ t: r.ticker, d: new Date(new Date(r.d).setHours(12, 0, 0, 0)), v: r.gross || 0, k: "c" }))
\t\t\t.concat(calConf().map(p => ({ t: p.t, d: new Date(p.d.getFullYear(), p.d.getMonth(), p.d.getDate(), 12), v: p.v || 0, k: "c", conf: !!p.conf })))
\t\t\t.filter(e => e.d >= ini && e.d <= fin);''')
cambia('c.length ? gxE(sum(c, x => x.v)) : ""', 'c.length ? (c.every(x => x.conf) ? "✓\\u00A0" : "") + gxE(sum(c, x => x.v)) : ""')
cambia('const der1 = e.k === "d" ? `<b class="num">${maEur(e.v, 2)}</b>`', 'const der1 = e.k === "d" ? `<b class="num">${e.conf && !pas ? "✓\\u00A0" : ""}${maEur(e.v, 2)}</b>`')
cambia('const izq = e.k === "d" ? dia :', 'const izq = e.k === "d" ? dia + (e.conf && !pas && calHojaT(e) ? " · " + maEsc(calHojaT(e)) : "") :')

# 3b · cuadre: en un cobro previsto cuya fecha ex-dividendo ya ha pasado, valen las acciones que tenías entonces, no las de hoy
# (lo que compres después no cobra ese dividendo y lo que vendas después sí). Sin fecha anunciada, o si aún no ha llegado, las de hoy.
cambia('''\t\tconst nAcc = v => `${nf(v % 1 ? 2 : 0).format(v)} ${v === 1 ? "acción" : "acciones"}`,
\t\t\tmal = [...g.values()]
\t\t\t\t.map(x => ({ ...x, p: tk.get(x.r.ticker) }))
\t\t\t\t.map(x => ({ ...x, c: x.p ? x.p.shares || 0 : 0 }))''',
'''\t\t// tuyo · la fecha ex-dividendo ya pasada de un cobro: la del dividendo anunciado más cercano (a ±45 días), si ese cobro es también el más cercano a él
\t\tconst G = [...g.values()], lejos = (r, a) => Math.abs(day(r.d) - calYmd(a.pago)),
\t\t\tcorte = r => {
\t\t\t\tconst a = ((CALT.get(r.ticker) || {}).dv || []).slice().sort((x, y) => lejos(r, x) - lejos(r, y))[0];
\t\t\t\tif (!a || !a.ex || lejos(r, a) > 45.5 * 864e5 || G.some(x => x.r.ticker === r.ticker && lejos(x.r, a) < lejos(r, a))) return null;
\t\t\t\tconst ex = calYmd(a.ex);
\t\t\t\treturn ex <= calHoy() ? ex : null;
\t\t\t};
\t\tconst nAcc = v => `${nf(v % 1 ? 2 : 0).format(v)} ${v === 1 ? "acción" : "acciones"}`,
\t\t\tmal = G
\t\t\t\t.map(x => ({ ...x, p: tk.get(x.r.ticker), ex: corte(x.r) }))
\t\t\t\t.map(x => ({ ...x, c: x.ex ? calAcc(d, x.r.ticker, x.ex) : x.p ? x.p.shares || 0 : 0 }))''')
cambia('''pero ${x.c ? `en cartera''', '''pero ${x.ex ? `al llegar su fecha de corte (${cqF(x.ex)}) tenías ${x.c ? nAcc(x.c) : "ninguna"}` : x.c ? `en cartera''')
# y si las fechas del agente llegan después de la hoja, se vuelve a mirar (y se repinta solo si cambia el resultado)
cambia('''\t\tif (DATA) {
\t\t\tdrawn.universo = null;
\t\t\tpRowsFor = null;''',
'''\t\tif (DATA) {
\t\t\tconst n = cqAccPrev(DATA, DATA.pos), i = DATA.check.findIndex(c => c.l === n.l);
\t\t\tif (i >= 0 && (DATA.check[i].a !== n.a || DATA.check[i].note !== n.note)) {
\t\t\t\tDATA.check[i] = n;
\t\t\t\tsetTimeout(() => {
\t\t\t\t\tconst an = document.documentElement.classList.contains("m-app") ? maAncla() : null;
\t\t\t\t\trender({ ...DATA }); // una copia: el móvil no repinta si le llega el mismo objeto
\t\t\t\t\tif (an) maSostiene(an);
\t\t\t\t}, 0);
\t\t\t}
\t\t\tdrawn.universo = null;
\t\t\tpRowsFor = null;''')

# 5 · versión
v0 = re.search(r'const VER(\s*)=(\s*)"(v\d+)"', t).group(3)
if int(VERSION[1:]) <= int(v0[1:]): sys.exit(f"construir: VERSION ({VERSION}) tiene que ser mayor que la de su web ({v0})")
cambia(r'const VER(\s*)=(\s*)"v\d+"', lambda m: f'const VER{m.group(1)}={m.group(2)}"{VERSION}"', regex=True)
t = re.sub(r'\?v\d+"', f'?{VERSION}"', t)

# 6 · huellas de la CSP
hs = [base64.b64encode(hashlib.sha256(c.encode("utf-8")).digest()).decode()
      for at, c in re.findall(r'<script(?![^>]*\bsrc=)([^>]*)>(.*?)</script>', t, re.S) if "application/json" not in at]
cambia(r"script-src (?:'sha256-[A-Za-z0-9+/=]+' )+", lambda m: "script-src " + "".join(f"'sha256-{h}' " for h in hs), regex=True)

# a web/: se borra todo menos hermano/ y se copia
os.makedirs(OUT, exist_ok=True)
for n in os.listdir(OUT):
    if n == "hermano": continue
    p = os.path.join(OUT, n); shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
for n in os.listdir(A):
    if n in ("index.html", "ORIGEN.txt"): continue
    s, d = os.path.join(A, n), os.path.join(OUT, n)
    shutil.copytree(s, d) if os.path.isdir(s) else shutil.copy(s, d)
sw = open(os.path.join(OUT, "sw.js"), encoding="utf-8").read()
viejo = '\tif (ruta === "version.txt" || ruta === "sw.js") return;'
if sw.count(viejo) != 1: sys.exit("construir: sw.js no encaja")
sw = sw.replace(viejo, '\tif (ruta === "version.txt" || ruta === "sw.js" || ruta.startsWith("hermano/")) return; // tuyo: la app de tu hermano va aparte')
open(os.path.join(OUT, "sw.js"), "w", encoding="utf-8").write(sw)
open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(t)
open(os.path.join(OUT, "version.txt"), "w").write(VERSION + "\n")
open(os.path.join(OUT, ".nojekyll"), "w").close()

# comprobaciones: logos citados que existen, SRI de lib/ y nada del script
mal = [f for f in sorted(set(re.findall(r'"(logos/[\w.-]+\.webp)"', t))) if not os.path.exists(os.path.join(OUT, f))]
for src, integ in re.findall(r'<script[^>]*\bsrc="([^"?]+)[^"]*"[^>]*\bintegrity="([^"]+)"', t):
    alg, h = integ.split("-", 1)
    if base64.b64encode(hashlib.new(alg, open(os.path.join(OUT, src), "rb").read()).digest()).decode() != h: mal.append("SRI " + src)
if mal: sys.exit("construir: faltan o no cuadran: " + ", ".join(mal))
malos = []
for root, ds, fs in os.walk(OUT):
    if os.path.relpath(root, OUT).startswith("hermano"): continue
    for f in fs:
        p = os.path.join(root, f)
        if f.endswith(".gs") or f == "appsscript.json" or re.search(rb'AKfy[A-Za-z0-9_-]{30,}', open(p, "rb").read()): malos.append(p)
if malos: sys.exit("NO PUBLIQUES: hay un ID de script o un archivo del script en " + ", ".join(malos))
print(f"web/ construida ({VERSION}, sobre la de tu amigo {v0}): {len(hs)} scripts con huella · sin IDs de script")
