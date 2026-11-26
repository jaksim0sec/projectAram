import { spawnSync } from 'node:child_process';

const nodeMajor = Number(process.versions.node.split('.')[0]);
if (nodeMajor !== 22) {
  console.error(`FAIL Node.js: expected 22.x, got ${process.version}`);
  process.exitCode = 1;
} else {
  console.log(`PASS Node.js ${process.version}`);
}

function check(command, args, label) {
  const result = spawnSync(command, args, { encoding: 'utf8' });
  if (result.error || result.status !== 0) {
    console.error(`FAIL ${label}: ${result.error?.message ?? result.stderr.trim()}`);
    process.exitCode = 1;
    return;
  }
  console.log(`PASS ${label}: ${result.stdout.trim()}`);
}

check('python3', ['-c', 'import sys, json, sqlite3, venv; print(sys.version.split()[0]); sys.exit(0 if sys.version_info >= (3, 11) else 1)'], 'Python 3.11+ and standard library');
if (!process.exitCode) check(process.execPath, ['tools/check-infra.mjs'], 'TRACE infrastructure');
