import type { Component } from 'vue'
import { Bike, Bus, BusFront, Train, TrainFront } from '@lucide/vue'
import type { Transport } from '@/api/types'

export const TRANSPORT_ORDER: readonly Transport[] = [
  'metro',
  'cercanias',
  'emt',
  'interurbanos',
  'bicimad',
]

export const TRANSPORT_LABEL: Record<Transport, string> = {
  bicimad: 'BiciMAD',
  metro: 'Metro',
  cercanias: 'Cercanías',
  emt: 'EMT',
  interurbanos: 'Interurbanos',
}

export const TRANSPORT_ICON: Record<Transport, Component> = {
  bicimad: Bike,
  metro: TrainFront,
  cercanias: Train,
  emt: Bus,
  interurbanos: BusFront,
}

export const TRANSPORT_COLOR: Record<Transport, string> = {
  metro: '#2563EB',
  cercanias: '#7C3AED',
  emt: '#DC2626',
  interurbanos: '#16A34A',
  bicimad: '#EA580C',
}

export const STOP_NOUN: Record<Transport, string> = {
  bicimad: 'estación',
  metro: 'estación',
  cercanias: 'estación',
  emt: 'parada',
  interurbanos: 'parada',
}

export function isTransport(v: string): v is Transport {
  return (TRANSPORT_ORDER as readonly string[]).includes(v)
}

export function hasLines(t: Transport): boolean {
  return t === 'metro' || t === 'cercanias'
}

export function stopPath(t: Transport, id: string): string {
  return `/parada/${t}/${encodeURIComponent(id)}`
}
