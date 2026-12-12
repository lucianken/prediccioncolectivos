// Arma data/ml/recorridos/g1p_relevamiento/line_shapes = G1 (proyectoconsola 89bdc9c) + capa propia de proyectoconsola (34A)
// + los propios de medición de este experimento (propios/<línea>/*.json), vigentes en --fecha,
// con la misma funcion `armar` de proyectoconsola (lib/recorridos_propios.js). Los archivos de las lineas que el armado no
// cambia se copian byte a byte de G1; solo se reescriben las lineas con propios (hoy la 34).
// Uso (desde `prediccion colectivos`): node experiments/fraccionados/relevamiento/armar_relevamiento.js [--fecha 2026-09-15]
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const RAIZ = path.resolve(__dirname, '../../..');
const EXP = path.join(__dirname, 'propios');
const CONSOLA = path.resolve(RAIZ, '../proyectoconsola');
const { armar, validarLineas } = require(path.join(CONSOLA, 'lib/recorridos_propios'));
const G1 = path.join(RAIZ, 'data/ml/recorridos/89bdc9c/line_shapes');
const SALIDA = path.join(RAIZ, 'data/ml/recorridos/g1p_relevamiento/line_shapes');
const PROPIOS = path.join(CONSOLA, 'data/recorridos_propios');
const i = process.argv.indexOf('--fecha');
const fecha = i > 0 ? process.argv[i + 1] : '2026-09-15';
const sha = (b) => crypto.createHash('sha256').update(b).digest('hex');

const lineas = {};
for (const f of fs.readdirSync(G1).filter((x) => x.endsWith('.json') && x !== 'index.json' && x !== 'ORIGEN.json')) {
  lineas[f.slice(0, -5)] = JSON.parse(fs.readFileSync(path.join(G1, f), 'utf8'));
}
const propios = [];
for (const dir of [PROPIOS, EXP]) {
  for (const ln of fs.readdirSync(dir).sort()) {
    const sub = path.join(dir, ln);
    if (!fs.statSync(sub).isDirectory()) continue;
    for (const f of fs.readdirSync(sub).filter((x) => x.endsWith('.json')).sort()) {
      propios.push({ rel: `${dir === EXP ? 'relevamiento/' : ''}${ln}/${f}`, doc: JSON.parse(fs.readFileSync(path.join(sub, f), 'utf8')) });
    }
  }
}
const { lineas: armadas, reporte } = armar(lineas, propios.map((p) => p.doc), fecha);
const errores = validarLineas(armadas);
console.log(JSON.stringify(reporte));
if (reporte.conflictos.length || errores.length) { console.log(errores.slice(0, 20)); process.exit(1); }
fs.mkdirSync(SALIDA, { recursive: true });
const cambiadas = [];
for (const f of fs.readdirSync(G1)) {
  const ln = f.slice(0, -5);
  const src = path.join(G1, f);
  if (f === 'ORIGEN.json') continue;
  if (armadas[ln] && JSON.stringify(armadas[ln]) !== JSON.stringify(lineas[ln])) {
    fs.writeFileSync(path.join(SALIDA, f), JSON.stringify(armadas[ln]));
    cambiadas.push(ln);
  } else {
    fs.copyFileSync(src, path.join(SALIDA, f));
  }
}
// index.json: misma forma que G1 ({lines: {ln: {ramales, shortNames}}}), recalculado solo para las lineas cambiadas
const ixp = path.join(SALIDA, 'index.json');
const ix = JSON.parse(fs.readFileSync(ixp, 'utf8'));
for (const ln of cambiadas) {
  const r = armadas[ln].ramales;
  ix.lines[ln] = { ...ix.lines[ln], ramales: r.length, shortNames: [...new Set(r.map((x) => x.shortName))].sort() };
}
if (cambiadas.length) fs.writeFileSync(ixp, JSON.stringify(ix));
const huella = { base: 'data/ml/recorridos/89bdc9c/line_shapes (G1, proyectoconsola 89bdc9c) + 34A + propios de medición del relevamiento', fecha_armado: fecha,
  capa_propia: propios.map((p) => p.rel), capa_propia_sha256: sha(propios.map((p) => `${p.rel}\n${JSON.stringify(p.doc)}`).join('\n')),
  lineas_cambiadas: cambiadas, reporte };
fs.writeFileSync(path.join(path.dirname(SALIDA), 'armado.json'), JSON.stringify(huella, null, 2) + '\n');
console.log('cambiadas', cambiadas);
