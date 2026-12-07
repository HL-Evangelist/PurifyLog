// Written with the newest syntax the interface uses (optional chaining, ??, arrow functions, template
// strings, async functions, destructuring, spread). A browser that cannot read it skips this file, so the
// flag below stays unset and compat.js shows what to do. Keep it tiny.
const purifylogProbe = { a: { b: 1 } };
const { a: purifylogA } = purifylogProbe;
const purifylogAsync = async () => `${purifylogProbe?.a?.b ?? 2}`;
window.PURIFYLOG_MODERN_SYNTAX = [...[purifylogA]].length === 1 && typeof purifylogAsync === 'function';
