import { readFileSync, readdirSync, existsSync, statSync } from 'node:fs';
import { resolve, relative, dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { checkTasks } from './trace-contract.mjs';

const root = fileURLToPath(new URL('../', import.meta.url));
const full = p => resolve(root, p);
const exists = p => existsSync(full(p));
const errors = [];
const dirs = ['docs/tasks/active', 'docs/tasks/archive'];
const taskPaths = dirs.flatMap(dir => exists(dir) ? readdirSync(full(dir)).filter(n => n.endsWith('.json')).map(n => dir + '/' + n) : []);
const records = [];
for (const path of taskPaths) {
  try {
    const record = JSON.parse(readFileSync(full(path), 'utf8'));
    records.push(record);
    if (!path.endsWith('/' + record.id + '.json')) errors.push(path + ': filename/ID mismatch');
    const archived = path.includes('/archive/');
    if (archived !== (record.status === 'done')) errors.push(path + ': status/directory mismatch');
    if (record.detail !== path.slice(0,-5) + '.md') errors.push(path + ': Markdown/JSON path mismatch');
  } catch (err) { errors.push(path + ': invalid JSON (' + err.message + ')'); }
}
errors.push(...checkTasks(records, exists));

const markdown = [];
function walk(dir) {
  if (!exists(dir)) return;
  for (const entry of readdirSync(full(dir), { withFileTypes: true })) {
    const path = join(dir, entry.name);
    if (entry.isDirectory() && !['.git', 'node_modules'].includes(entry.name)) walk(path);
    else if (entry.isFile() && entry.name.endsWith('.md')) markdown.push(path);
  }
}
for (const dir of ['docs']) walk(dir);
for (const file of ['README.md', 'AGENTS.md']) if (exists(file)) markdown.push(file);
for (const file of markdown) {
  const body = readFileSync(full(file), 'utf8');
  for (const match of body.matchAll(/\]\(([^)\s]+)(?:\s+["'][^)]*["'])?\)/g)) {
    const href = match[1];
    if (href.startsWith('#') || /^[a-z][a-z0-9+.-]*:/i.test(href)) continue;
    const target = href.split(/[?#]/)[0];
    try {
      const path = resolve(dirname(full(file)), decodeURIComponent(target));
      const rel = relative(root, path);
      if (rel === '..' || rel.startsWith('../') || !existsSync(path)) errors.push(file + ': unresolved link ' + href);
    } catch { errors.push(file + ': invalid link ' + href); }
  }
}
if (errors.length) {
  console.error(errors.join('\n'));
  process.exitCode = 1;
} else console.log('PASS TRACE: ' + records.length + ' task records, ' + markdown.length + ' documents');

