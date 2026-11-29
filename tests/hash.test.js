import { parseHash, serializeHash } from '../web/js/state.js';
test('hash', () => {
  const s = {lat:'1',lon:'2',radius:'5',month:'2026-11'};
  expect(parseHash(serializeHash(s)).radius).toBe('5');
});