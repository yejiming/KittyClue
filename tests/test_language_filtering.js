const assert = require("node:assert/strict");

function pickRecords(records, lang) {
  const grouped = new Map();
  records.forEach((record) => {
    if (!grouped.has(record.id)) grouped.set(record.id, []);
    grouped.get(record.id).push(record);
  });
  return Array.from(grouped.values())
    .map((variants) => variants.find((item) => item.language_code === lang))
    .filter(Boolean);
}

const records = [
  { id: "a", language_code: "en", title: "English A" },
  { id: "a", language_code: "zh", title: "Chinese A" },
  { id: "b", language_code: "en", title: "English B" }
];

const result = pickRecords(records, "zh");

assert.equal(result.length, 1);
assert.equal(result[0].title, "Chinese A");
