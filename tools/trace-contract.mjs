// TRACE의 저장소 상대 경로와 구조화 작업 레코드 검증. 런타임/모델 로직과 독립.
export const validPath = path => typeof path === 'string' && path.length > 0 &&
  !path.startsWith('/') && !path.includes('\\') &&
  !path.split('/').some(part => !part || part === '.' || part === '..') &&
  !/[\x00-\x1f]/.test(path);
const states = new Set(['planned', 'in_progress', 'blocked', 'done']);
export function checkTasks(records, exists) {
  const errors = [], ids = new Set(), claims = [];
  for (const record of records) {
    const id = record?.id ?? '(missing id)';
    const err = message => errors.push(id + ': ' + message);
    if (typeof id !== 'string' || !/^[A-Z][A-Z0-9]*-\d{3,}$/.test(id)) err('invalid task id');
    if (ids.has(id)) err('duplicate task id');
    ids.add(id);
    if (!states.has(record?.status)) err('invalid status');
    if (!/^[0-9a-f]{40}$/i.test(record?.baseline ?? '')) err('invalid baseline SHA');
    if (!validPath(record?.detail) || !exists(record.detail)) err('missing task detail');
    if (!Array.isArray(record?.scope) || !record.scope.length || record.scope.some(p => !validPath(p))) err('invalid scope');
    else if (['in_progress', 'blocked'].includes(record.status)) for (const p of record.scope) claims.push([id, p]);
    if (!Array.isArray(record?.contracts) || record.contracts.some(p => !validPath(p) || !exists(p))) err('missing/invalid contract');
    if (!Array.isArray(record?.dependencies) || record.dependencies.some(d => typeof d !== 'string' || !/^[A-Z][A-Z0-9]*-\d{3,}$/.test(d) || d === id)) err('invalid dependencies');
    if (typeof record?.next !== 'string' || !record.next.trim()) err('missing next action');
  }
  for (const record of records) for (const dep of record?.dependencies ?? []) {
    if (!ids.has(dep)) errors.push(record.id + ': unknown dependency ' + dep);
  }
  for (let i = 0; i < claims.length; i++) for (let j = i + 1; j < claims.length; j++) {
    const [a,p] = claims[i], [b,q] = claims[j];
    if (a !== b && (p === q || p.startsWith(q + '/') || q.startsWith(p + '/'))) {
      errors.push('overlapping active scopes: ' + a + ' ' + p + ' / ' + b + ' ' + q);
    }
  }
  return errors;
}
