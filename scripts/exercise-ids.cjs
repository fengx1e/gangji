// Reserve a new public ID before adding a row. Never recalculate IDs from catalog order.
const fs = require('node:fs');
const path = require('node:path');

function nextId(registry) {
  let max = 0;
  for (const id of Object.keys(registry)) {
    if (!/^lyd_[0-9]{4,}$/.test(id)) throw Error('Unknown exercise ID ' + id);
    const n = Number(id.slice(4));
    if (!Number.isSafeInteger(n) || n < 1 || 'lyd_' + String(n).padStart(4,'0') !== id)
      throw Error('Invalid exercise ID ' + id);
    max = Math.max(max,n);
  }
  return 'lyd_' + String(max + 1).padStart(4,'0');
}

if (require.main === module) {
  const file = path.join(__dirname,'exercise-ids.json');
  const registry = JSON.parse(fs.readFileSync(file,'utf8'));
  const id = nextId(registry);
  if (process.argv.length === 3 && process.argv[2] === '--reserve') {
    registry[id] = null;
    fs.writeFileSync(file,JSON.stringify(registry,null,2) + '\n');
  } else if (process.argv.length !== 2) {
    throw Error('Usage: node scripts/exercise-ids.cjs [--reserve]');
  }
  console.log(id);
}
module.exports = {nextId};
