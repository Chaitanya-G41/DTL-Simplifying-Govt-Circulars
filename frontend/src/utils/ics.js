const INDIC_DIGIT_MAP = {
  '೦': '0', '೧': '1', '೨': '2', '೩': '3', '೪': '4', '೫': '5', '೬': '6', '೭': '7', '೮': '8', '೯': '9',
  '०': '0', '१': '1', '२': '2', '३': '3', '४': '4', '५': '5', '६': '6', '७': '7', '८': '8', '९': '9',
  '௦': '0', '௧': '1', '௨': '2', '௩': '3', '௪': '4', '௫': '5', '௬': '6', '௭': '7', '௮': '8', '௯': '9',
  '౦': '0', '౧': '1', '౨': '2', '౩': '3', '౪': '4', '౫': '5', '౬': '6', '౭': '7', '౮': '8', '౯': '9',
}

const MONTHS = {
  jan: 1, january: 1, feb: 2, february: 2, mar: 3, march: 3, apr: 4, april: 4,
  may: 5, jun: 6, june: 6, jul: 7, july: 7, aug: 8, august: 8,
  sep: 9, sept: 9, september: 9, oct: 10, october: 10, nov: 11, november: 11, dec: 12, december: 12,
}

function normalizeDigits(text) {
  return String(text || '').replace(/[೦-೯०-९௦-௯౦-౯]/g, (ch) => INDIC_DIGIT_MAP[ch] || ch)
}

export function parseDeadlineDate(value) {
  const norm = normalizeDigits(value).trim()
  if (!norm) return null

  const iso = norm.match(/(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})/)
  if (iso) {
    return new Date(Number(iso[1]), Number(iso[2]) - 1, Number(iso[3]))
  }

  const dmy = norm.match(/(\d{1,2})[-/.](\d{1,2})[-/.](\d{2,4})/)
  if (dmy) {
    const year = Number(dmy[3]) < 100 ? 2000 + Number(dmy[3]) : Number(dmy[3])
    return new Date(year, Number(dmy[2]) - 1, Number(dmy[1]))
  }

  const textMonth = norm.match(/(\d{1,2})(?:st|nd|rd|th)?[\s,-]+([A-Za-z]+)[\s,.-]+(\d{4})/)
  if (textMonth && MONTHS[textMonth[2].toLowerCase()]) {
    return new Date(Number(textMonth[3]), MONTHS[textMonth[2].toLowerCase()] - 1, Number(textMonth[1]))
  }

  return null
}

export function computeDaysLeft(value) {
  const dt = parseDeadlineDate(value)
  if (!dt || Number.isNaN(dt.getTime())) return null
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  dt.setHours(0, 0, 0, 0)
  return Math.round((dt.getTime() - today.getTime()) / (1000 * 60 * 60 * 24))
}

function pad(n) {
  return String(n).padStart(2, '0')
}

export function downloadDeadlineIcs(card) {
  const dt = parseDeadlineDate(card?.deadline?.value)
  if (!dt) return false

  const nextDay = new Date(dt)
  nextDay.setDate(nextDay.getDate() + 1)

  const dtStart = `${dt.getFullYear()}${pad(dt.getMonth() + 1)}${pad(dt.getDate())}`
  const dtEnd = `${nextDay.getFullYear()}${pad(nextDay.getMonth() + 1)}${pad(nextDay.getDate())}`
  const now = new Date()
  const stamp = `${now.getUTCFullYear()}${pad(now.getUTCMonth() + 1)}${pad(now.getUTCDate())}T${pad(now.getUTCHours())}${pad(now.getUTCMinutes())}${pad(now.getUTCSeconds())}Z`

  const summary = (card.title || 'Circular Deadline').replace(/[\r\n,;]/g, ' ')
  const desc = `Issuing body: ${card.issuing_body || 'Official Notice'}. Check the original circular before acting.`

  const ics = [
    'BEGIN:VCALENDAR',
    'VERSION:2.0',
    'PRODID:-//Circular Simplifier//EN',
    'BEGIN:VEVENT',
    `UID:circular-deadline-${dtStart}@circular-simplifier`,
    `DTSTAMP:${stamp}`,
    `DTSTART;VALUE=DATE:${dtStart}`,
    `DTEND;VALUE=DATE:${dtEnd}`,
    `SUMMARY:${summary}`,
    `DESCRIPTION:${desc}`,
    'BEGIN:VALARM',
    'ACTION:DISPLAY',
    'DESCRIPTION:Circular deadline tomorrow',
    'TRIGGER:-P1D',
    'END:VALARM',
    'END:VEVENT',
    'END:VCALENDAR',
  ].join('\r\n')

  const blob = new Blob([ics], { type: 'text/calendar;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `circular-deadline-${dtStart}.ics`
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
  return true
}
