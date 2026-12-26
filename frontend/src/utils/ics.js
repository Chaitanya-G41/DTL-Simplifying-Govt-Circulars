const INDIC_DIGIT_MAP = {
  '೦': '0', '೧': '1', '೨': '2', '೩': '3', '೪': '4', '೫': '5', '೬': '6', '೭': '7', '೮': '8', '೯': '9',
  '०': '0', '१': '1', '२': '2', '३': '3', '४': '4', '५': '5', '६': '6', '७': '7', '८': '8', '९': '9',
  '௦': '0', '௧': '1', '௨': '2', '௩': '3', '௪': '4', '௫': '5', '௬': '6', '௭': '7', '௮': '8', '௯': '9',
  '౦': '0', '౧': '1', '౨': '2', '౩': '3', '౪': '4', '౫': '5', '౬': '6', '౭': '7', '౮': '8', '౯': '9',
}

import { MONTHS } from './months.js'

function validDate(year, month, day) {
  if (year < 1900 || year > 2100 || month < 1 || month > 12 || day < 1 || day > 31) return null
  const date = new Date(year, month - 1, day)
  return date.getFullYear() === year && date.getMonth() === month - 1 && date.getDate() === day ? date : null
}

function normalizeDigits(text) {
  return String(text || '').replace(/[೦-೯०-९௦-௯౦-౯]/g, (ch) => INDIC_DIGIT_MAP[ch] || ch)
}

export function parseDeadlineDate(value) {
  const norm = normalizeDigits(value).trim()
  if (!norm) return null

  const iso = norm.match(/(?<!\d)(\d{4})\s*[-/.]\s*(\d{1,2})\s*[-/.]\s*(\d{1,2})(?!\d)/)
  if (iso) {
    return validDate(Number(iso[1]), Number(iso[2]), Number(iso[3]))
  }

  const dmy = norm.match(/(?<!\d)(\d{1,2})\s*[-/.]\s*(\d{1,2})\s*[-/.]\s*(\d{2,4})(?!\d)/)
  if (dmy) {
    const year = Number(dmy[3]) < 100 ? 2000 + Number(dmy[3]) : Number(dmy[3])
    return validDate(year, Number(dmy[2]), Number(dmy[1]))
  }

  const textMonth = norm.match(/(?<!\d)(\d{1,2})(?:st|nd|rd|th)?[\s,-]+([^\s,.-]+)[\s,.-]+(\d{4})(?!\d)/i)
  if (textMonth && MONTHS[textMonth[2].toLowerCase()]) {
    return validDate(Number(textMonth[3]), MONTHS[textMonth[2].toLowerCase()], Number(textMonth[1]))
  }

  const monthFirst = norm.match(/([^\s,.-]+)\s+(\d{1,2})(?:st|nd|rd|th)?[\s,]+(\d{4})(?!\d)/i)
  if (monthFirst && MONTHS[monthFirst[1].toLowerCase()]) {
    return validDate(Number(monthFirst[3]), MONTHS[monthFirst[1].toLowerCase()], Number(monthFirst[2]))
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

const eventIds = new WeakMap()

function eventId(card) {
  if (card.document_id) return card.document_id
  if (!eventIds.has(card)) {
    eventIds.set(card, globalThis.crypto?.randomUUID?.() || `${Date.now()}-${Math.random().toString(36).slice(2)}`)
  }
  return eventIds.get(card)
}

const escapeText = (value) => String(value).replace(/\\/g, '\\\\').replace(/\r?\n/g, '\\n').replace(/[,;]/g, '\\$&')

function foldLine(line) {
  const encoder = new TextEncoder()
  const parts = []
  let part = '', bytes = 0
  for (const character of line) {
    const size = encoder.encode(character).length
    if (bytes + size > 75) {
      parts.push(part)
      part = ' '
      bytes = 1
    }
    part += character
    bytes += size
  }
  parts.push(part)
  return parts.join('\r\n')
}

export function buildDeadlineIcs(card) {
  if (card?.deadline?.status !== 'verified') return null
  const dt = parseDeadlineDate(card.deadline.normalized_date || card.deadline.value)
  if (!dt) return null

  const nextDay = new Date(dt)
  nextDay.setDate(nextDay.getDate() + 1)

  const dtStart = `${dt.getFullYear()}${pad(dt.getMonth() + 1)}${pad(dt.getDate())}`
  const dtEnd = `${nextDay.getFullYear()}${pad(nextDay.getMonth() + 1)}${pad(nextDay.getDate())}`
  const now = new Date()
  const stamp = `${now.getUTCFullYear()}${pad(now.getUTCMonth() + 1)}${pad(now.getUTCDate())}T${pad(now.getUTCHours())}${pad(now.getUTCMinutes())}${pad(now.getUTCSeconds())}Z`

  const summary = card.title || 'Circular Deadline'
  const desc = `Issuing body: ${card.issuing_body || 'Official Notice'}. Check the original circular before acting.`

  return [
    'BEGIN:VCALENDAR',
    'VERSION:2.0',
    'PRODID:-//Circular Simplifier//EN',
    'BEGIN:VEVENT',
    `UID:circular-${eventId(card)}@circular-simplifier`,
    `DTSTAMP:${stamp}`,
    `DTSTART;VALUE=DATE:${dtStart}`,
    `DTEND;VALUE=DATE:${dtEnd}`,
    `SUMMARY:${escapeText(summary)}`,
    `DESCRIPTION:${escapeText(desc)}`,
    'BEGIN:VALARM',
    'ACTION:DISPLAY',
    'DESCRIPTION:Circular deadline tomorrow',
    'TRIGGER:-P1D',
    'END:VALARM',
    'END:VEVENT',
    'END:VCALENDAR',
  ].map(foldLine).join('\r\n') + '\r\n'
}

export function downloadDeadlineIcs(card) {
  const ics = buildDeadlineIcs(card)
  if (!ics) return false
  const blob = new Blob([ics], { type: 'text/calendar;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = 'circular-deadline.ics'
  document.body.appendChild(link)
  link.click()
  link.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
  return true
}
