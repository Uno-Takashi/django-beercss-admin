// Builds everything under src/beercss_admin/static/beercss_admin that is not written by hand, the icon data, the
// colour scales and the licence notices. `--check` fails when the committed files differ from a fresh build.
import { copyFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { basename, dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { build } from 'esbuild';
import { openSync } from 'fontkit';

const here = dirname(fileURLToPath(import.meta.url));
const modules = join(here, 'node_modules');
const root = join(here, '..');
const PACKAGE = 'src/beercss_admin';
const STATIC = `${PACKAGE}/static/beercss_admin`;
const check = process.argv.includes('--check');
const out = check ? mkdtempSync(join(tmpdir(), 'beercss-admin-')) : root;
const written = [];

const target = (path) => {
  const file = join(out, path);
  mkdirSync(dirname(file), { recursive: true });
  written.push(path);
  return file;
};

// The stylesheet: Beer CSS from its sources and our own files in one. Of Beer CSS, two parts stay out: the fonts, which
// also name a server that is not ours, and the shapes, which are pictures of 160 kB. The dark scheme is a class of
// `html`, because the page has no `body` yet when the script sets it.
const BEER = join(modules, 'beercss/src/cdn');
const beer = {
  name: 'beercss',
  setup(build) {
    build.onLoad({ filter: /beercss[\\/]src[\\/]cdn[\\/].*\.css$/ }, ({ path }) => {
      if (/(?:font|shape)\.css$/.test(path)) return { contents: '', loader: 'css' };
      const contents = readFileSync(path, 'utf8')
        .replaceAll('body.dark', ':root.dark')
        .replaceAll('body.light', ':root.light')
        .replaceAll(/(@import "\.\/(\w+)\/[^"]+");/g, (_, rule, folder) => `${rule} layer(${folder === 'settings' ? folder : 'rest'});`)
        .replaceAll(/url\(\.\.\/shapes\/([a-z0-9-]+\.svg)\)(?: format\("[a-z]+"\))?(?:, url\(https:[^)]*\))?/g, (_, name) => {
          const picture = readFileSync(join(BEER, 'shapes', name), 'utf8').trim();
          return `url("data:image/svg+xml,${encodeURIComponent(picture)}")`;
        });
      if (contents.includes('https:')) throw new Error(`${path} links to a server.`);
      return { contents, loader: 'css' };
    });
  },
};

async function buildStylesheet() {
  await build({
    entryPoints: [join(here, 'src/beercss-admin.css')],
    outfile: target(`${STATIC}/css/beercss-admin.css`),
    bundle: true,
    minify: true,
    target: 'esnext',
    external: ['*.svg', '*.woff2'],
    plugins: [beer],
    logLevel: 'warning',
  });
}

// The names of the icons in the font. A name is a ligature: its letters become one picture.
function namesIn(font) {
  const symbols = openSync(font);
  const letterOf = new Map([...symbols.characterSet].map((code) => [symbols.glyphForCodePoint(code).id, String.fromCodePoint(code)]));
  const names = [];
  for (const lookup of symbols.GSUB.lookupList.toArray()) {
    for (let table of lookup.subTables) {
      table = table.extension ?? table;
      if (!table.ligatureSets) continue;
      const { glyphs, rangeRecords } = table.coverage;
      const first = glyphs ?? rangeRecords.flatMap(({ start, end }) => Array.from({ length: end - start + 1 }, (_, i) => start + i));
      table.ligatureSets.toArray().forEach((set, index) => {
        for (const { components } of set) names.push([first[index], ...components].map((glyph) => letterOf.get(glyph)).join(''));
      });
    }
  }
  return names;
}

function buildIcons() {
  const font = 'fonts/material-symbols-outlined.woff2';
  copyFileSync(join(BEER, font), target(`${STATIC}/${font}`));
  const names = namesIn(join(BEER, font));
  writeFileSync(target(`${PACKAGE}/data/symbols.json`), `${JSON.stringify([...new Set(names)].sort())}\n`);
  return names;
}

// Scripts from their packages. The source maps are not shipped, and `ManifestStaticFilesStorage` fails on a reference
// to a missing file.
function copyScripts() {
  for (const [from, to] of [
    ['chart.js/dist/chart.umd.min.js', 'chart.umd.min.js'],
  ]) {
    const script = readFileSync(join(modules, from), 'utf8').replace(/\n\/\/# sourceMappingURL=.*\s*$/, '');
    writeFileSync(target(`${STATIC}/js/${to}`), `${script.trimEnd()}\n`);
  }
}

// Pictures for markup that only CSS can reach. Their colours fit light and dark pages.
function buildPictures() {
  const picture = (icon) => readFileSync(join(modules, `@material-symbols/svg-400/outlined/${icon}.svg`), 'utf8').trim();
  for (const [name, icon, colour] of [
    ['yes', 'check_circle', '#2e9e4f'],
    ['no', 'cancel', '#dc3c33'],
    ['unknown', 'help', '#7a757f'],
    ['calendar', 'calendar_today', '#7a757f'],
    ['clock', 'schedule', '#7a757f'],
    ['search', 'search', '#7a757f'],
    ['left', 'chevron_left', '#7a757f'],
    ['right', 'chevron_right', '#7a757f'],
    ['add', 'add', '#7a757f'],
    ['change', 'edit', '#7a757f'],
    ['delete', 'delete', '#7a757f'],
    ['view', 'visibility', '#7a757f'],
    ['arrow-down', 'arrow_drop_down', '#7a757f'],
  ]) {
    writeFileSync(target(`${STATIC}/img/${name}.svg`), `${picture(icon).replace('<svg ', `<svg fill="${colour}" `)}\n`);
  }
}

// Tailwind's colour scales for THEME_ACCENT and THEME_BASE.
function buildPalettes() {
  const theme = readFileSync(join(modules, 'tailwindcss/theme.css'), 'utf8');
  const scales = {};
  for (const [, name, weight, value] of theme.matchAll(/--color-([a-z]+)-(\d+):\s*([^;]+);/g)) {
    (scales[name] ??= {})[weight] = value.trim();
  }
  const python = Object.entries(scales)
    .map(([name, scale]) => {
      const rows = Object.entries(scale).map(([weight, value]) => `        "${weight}": "${value}",`);
      return `    "${name}": {\n${rows.join('\n')}\n    },`;
    })
    .join('\n');
  writeFileSync(
    target(`${PACKAGE}/domain/_palettes.py`),
    `"""Tailwind CSS colour scales. Generated by frontend/build.mjs; do not edit."""\n\nPALETTES: dict[str, dict[str, str]] = {\n${python}\n}\n`,
  );
}

// The licences of everything that is copied or compiled into the package.
function buildNotices() {
  const notice = (name, used, text) => `## ${name}\n\nPart of ${used}.\n\n\`\`\`text\n${text}\n\`\`\`\n`;
  const notices = [
    ['Beer CSS', 'beercss', 'the stylesheet'],
    ['Tailwind CSS', 'tailwindcss', 'the colour scales'],
    ['Chart.js', 'chart.js', '`chart.umd.min.js`'],
    ['@kurkle/color', '@kurkle/color', '`chart.umd.min.js`'],
    ['Material Symbols', '@material-symbols/svg-400', 'the font and the pictures'],
  ].map(([name, dir, used]) => {
    const { version } = JSON.parse(readFileSync(join(modules, dir, 'package.json'), 'utf8'));
    const license = readdirSync(join(modules, dir)).find((file) => /^licen[cs]e/i.test(file));
    const text = readFileSync(join(modules, dir, license), 'utf8').trim();
    return notice(`${name} ${version}`, used, text);
  });
  notices.push(notice('Django', 'the templates', readFileSync(join(here, 'licenses/django.txt'), 'utf8').trim()));
  writeFileSync(
    target('THIRD_PARTY_NOTICES.md'),
    `# Third-party notices\n\nThe package contains code and data from these projects. Generated by frontend/build.mjs.\n\n${notices.join('\n')}`,
  );
}

function failIfStale() {
  const stale = written.filter(
    (path) => !existsSync(join(root, path)) || !readFileSync(join(root, path)).equals(readFileSync(join(out, path))),
  );
  rmSync(out, { recursive: true, force: true });
  if (stale.length) {
    console.error(`Out of date, run "npm --prefix frontend run build":\n${stale.join('\n')}`);
    process.exit(1);
  }
}

await buildStylesheet();
const names = buildIcons();
copyScripts();
buildPictures();
buildPalettes();
buildNotices();
if (check) failIfStale();
console.log(`${check ? 'Checked' : 'Built'} ${written.length} files, ${names.length} icons.`);
