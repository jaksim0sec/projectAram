import test from 'node:test';
import assert from 'node:assert/strict';
import { checkTasks, validPath } from '../tools/trace-contract.mjs';

const SHA = '0123456789abcdef0123456789abcdef01234567';
const task = (id, scope, status = 'in_progress') => ({
  id, status, baseline: SHA, detail: 'docs/tasks/active/' + id + '.md',
  scope, contracts: [], dependencies: [], next: id + '/T1'
});
const exists = path => path.endsWith('.md');
test('valid relative paths reject root traversal', () => {
  assert.equal(validPath('src/core/model.js'), true);
  for (const path of ['../secret', '/etc/passwd', 'a//b', 'a\\b', '.', 'a/../b']) assert.equal(validPath(path), false);
});
test('valid tasks pass, overlapping active scopes fail', () => {
  const a = task('MODEL-001', ['src/model']);
  const b = task('DATA-002', ['src/data']);
  assert.deepEqual(checkTasks([a,b], exists), []);
  b.scope = ['src/model/tokenizer.js'];
  assert.match(checkTasks([a,b], exists).join('\n'), /overlapping active scopes/);
});
test('planned tasks do not claim active scope', () => {
  const a = task('MODEL-001', ['src/model'], 'planned');
  const b = task('MODEL-002', ['src/model']);
  assert.deepEqual(checkTasks([a,b], exists), []);
});
test('bad ID, SHA, missing detail, missing dependency are failures', () => {
  const a = task('MODEL-001', ['src/model']);
  a.baseline = 'wrong';
  a.detail = 'bad';
  a.dependencies = ['MODEL-999'];
  const messages = checkTasks([a], exists).join('\n');
  assert.match(messages, /invalid baseline SHA/);
  assert.match(messages, /missing task detail/);
  assert.match(messages, /unknown dependency/);
  assert.match(checkTasks([a,a], exists).join('\n'), /duplicate task id/);
});

