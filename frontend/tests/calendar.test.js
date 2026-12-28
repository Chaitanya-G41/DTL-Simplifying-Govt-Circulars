import assert from 'node:assert/strict'
import test from 'node:test'
import { buildDeadlineIcs, parseDeadlineDate } from '../src/utils/ics.js'

test('calendar parses backend formats and all supported month scripts', () => {
  for (const input of ['30 December 2026', 'December 30, 2026', '30 ಡಿಸೆಂಬರ್ 2026', '३० दिसंबर २०२६', '30 டிசம்பர் 2026', '30 డిసెంబర్ 2026']) {
    const date = parseDeadlineDate(input)
    assert.ok(date, input)
    assert.deepEqual([date.getFullYear(), date.getMonth() + 1, date.getDate()], [2026, 12, 30])
  }
  const spaced = parseDeadlineDate('11.01 .2027')
  assert.deepEqual([spaced.getFullYear(), spaced.getMonth() + 1, spaced.getDate()], [2027, 1, 11])
})

test('calendar rejects impossible dates without rolling to another month', () => {
  for (const input of ['31/02/2026', '29/02/2025', '2026-04-31', '31 April 2026', '00/12/2026']) {
    assert.equal(parseDeadlineDate(input), null, input)
  }
  assert.equal(parseDeadlineDate('29/02/2028').getDate(), 29)
})

test('calendar events have distinct document IDs, stable exports, and escaped text', () => {
  const a = { title: 'Circular A; action\nneeded', deadline: { value: '30/12/2026', status: 'verified' } }
  const b = { ...a, title: 'Circular B' }
  const uid = (text) => text.match(/^UID:.*$/m)[0]
  assert.notEqual(uid(buildDeadlineIcs(a)), uid(buildDeadlineIcs(b)))
  assert.equal(uid(buildDeadlineIcs(a)), uid(buildDeadlineIcs(a)))
  assert.match(buildDeadlineIcs(a), /SUMMARY:Circular A\\; action\\nneeded/)
  const translated = { ...a, document_id: 'document-A', deadline: { status: 'verified', value: 'localized text', normalized_date: '2026-12-30' } }
  assert.match(buildDeadlineIcs(translated), /DTSTART;VALUE=DATE:20261230/)
  assert.equal(buildDeadlineIcs({ ...a, deadline: { ...a.deadline, status: 'check' } }), null)
})
