import { h, type Component, type FunctionalComponent } from 'vue'
import { Bike, Bus, BusFront, TrainFront, TrainTrack } from '@lucide/vue'
import type { Transport } from '@/api/types'
import { t } from '@/i18n'
import metroUrl from '@/assets/transports/metro.svg'
import emtUrl from '@/assets/transports/emt.svg'
import cercaniasUrl from '@/assets/transports/cercanias.svg'
import interurbanosUrl from '@/assets/transports/interurbanos.svg'
import bicimadUrl from '@/assets/transports/bicimad.svg'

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

export const TRANSPORT_GLYPH: Record<Transport, Component> = {
  bicimad: Bike,
  metro: TrainFront,
  cercanias: TrainTrack,
  emt: Bus,
  interurbanos: BusFront,
}

function logo(src: string): FunctionalComponent<{ size?: number }> {
  const comp: FunctionalComponent<{ size?: number }> = (props, { attrs }) =>
    h('img', {
      ...attrs,
      src,
      width: props.size,
      height: props.size,
      alt: (attrs['aria-label'] as string | undefined) ?? '',
      draggable: false,
      class: ['object-contain', attrs.class as string | undefined],
    })
  comp.props = { size: Number }
  return comp
}

export const TRANSPORT_ICON: Record<Transport, Component> = {
  bicimad: logo(bicimadUrl),
  metro: logo(metroUrl),
  cercanias: logo(cercaniasUrl),
  emt: logo(emtUrl),
  interurbanos: logo(interurbanosUrl),
}

export const TRANSPORT_COLOR: Record<Transport, string> = {
  metro: '#DC2626',
  cercanias: '#7C3AED',
  emt: '#2563EB',
  interurbanos: '#16A34A',
  bicimad: '#EA580C',
}

export const STOP_NOUN: Record<Transport, string> = {
  get bicimad() {
    return t('common.station')
  },
  get metro() {
    return t('common.station')
  },
  get cercanias() {
    return t('common.station')
  },
  get emt() {
    return t('common.stop')
  },
  get interurbanos() {
    return t('common.stop')
  },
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
