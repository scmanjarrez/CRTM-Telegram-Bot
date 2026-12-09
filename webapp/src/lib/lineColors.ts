import type { Transport } from '@/api/types'

export interface LineColor {
  bg: string
  fg: string
}

interface ColorSpec {
  bg: string
  fg?: string
}

const GRAY: ColorSpec = { bg: '#7A7A7A' }

const METRO: Record<string, ColorSpec> = {
  '1': { bg: '#2DBEF0' },
  '2': { bg: '#FF0000' },
  '3': { bg: '#FFDF00', fg: '#000000' },
  '4': { bg: '#824100' },
  '5': { bg: '#96BF0D' },
  '6': { bg: '#999999', fg: '#1C1C1E' },
  '7': { bg: '#FF7F00' },
  '8': { bg: '#F25DAF' },
  '9': { bg: '#A60084' },
  '10': { bg: '#00008F' },
  '11': { bg: '#339933' },
  '12': { bg: '#A49800' },
  R: { bg: '#FFFFFF', fg: '#000000' },
  ML1: { bg: '#00539F' },
  ML2: { bg: '#8D2B3F' },
}

const CERCANIAS: Record<string, ColorSpec> = {
  C1: { bg: '#5FB4E5' },
  C2: { bg: '#00A651' },
  C3: { bg: '#A31E8B' },
  C4: { bg: '#004B87' },
  C5: { bg: '#FFD100', fg: '#000000' },
  C7: { bg: '#E31837' },
  C8: { bg: '#7A7A7A' },
  C9: { bg: '#F58220' },
  C10: { bg: '#8DC63F' },
}

const FIXED: Record<Exclude<Transport, 'metro' | 'cercanias'>, ColorSpec> = {
  emt: { bg: '#00539F', fg: '#FFFFFF' },
  interurbanos: { bg: '#00843D', fg: '#FFFFFF' },
  bicimad: { bg: '#E30613', fg: '#FFFFFF' },
}

function channel(value: number): number {
  const c = value / 255
  return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4
}

export function relativeLuminance(hex: string): number {
  const n = parseInt(hex.slice(1), 16)
  const r = channel((n >> 16) & 0xff)
  const g = channel((n >> 8) & 0xff)
  const b = channel(n & 0xff)
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

function resolve(spec: ColorSpec): LineColor {
  const fg = spec.fg ?? (relativeLuminance(spec.bg) > 0.179 ? '#000000' : '#FFFFFF')
  return { bg: spec.bg, fg }
}

function lookup(transport: Transport, line: string): ColorSpec {
  switch (transport) {
    case 'metro':
      return METRO[line] ?? GRAY
    case 'cercanias':
      return CERCANIAS[line] ?? GRAY
    default:
      return FIXED[transport]
  }
}

export function lineColor(transport: Transport, line: string): LineColor {
  return resolve(lookup(transport, line.trim().toUpperCase()))
}
