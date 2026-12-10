import type { Component } from 'vue'
import {
  Cloud,
  CloudDrizzle,
  CloudFog,
  CloudLightning,
  CloudMoon,
  CloudRain,
  CloudSnow,
  CloudSun,
  Haze,
  Moon,
  Sun,
  Wind,
} from '@lucide/vue'

const ICON_BY_ID: ReadonlyMap<string, Component> = new Map<string, Component>([
  ['clearSkyDay', Sun],
  ['clearSkyNight', Moon],
  ['fewCloudsDay', CloudSun],
  ['fewCloudsNight', CloudMoon],
  ['cloudy', Cloud],
  ['undefined', Haze],
  ['rain', CloudRain],
  ['drizzle', CloudDrizzle],
  ['snow', CloudSnow],
  ['thunderstorm', CloudLightning],
  ['fog', CloudFog],
  ['mist', CloudFog],
  ['haze', Haze],
  ['wind', Wind],
])

type CodeRange = readonly [number, number]

const CODE_RANGES: ReadonlyArray<readonly [readonly CodeRange[], Component]> = [
  [[[1000, 1000]], Sun],
  [[[1003, 1003]], CloudSun],
  [[[1006, 1006], [1009, 1009]], Cloud],
  [[[1030, 1030], [1135, 1135], [1147, 1147]], CloudFog],
  [[[1036, 1036]], Haze],
  [
    [
      [1063, 1063],
      [1180, 1195],
      [1240, 1246],
    ],
    CloudRain,
  ],
  [
    [
      [1150, 1153],
      [1168, 1171],
    ],
    CloudDrizzle,
  ],
  [
    [
      [1066, 1066],
      [1114, 1114],
      [1210, 1225],
      [1255, 1258],
    ],
    CloudSnow,
  ],
  [
    [
      [1087, 1087],
      [1273, 1282],
    ],
    CloudLightning,
  ],
]

const KEYWORD_RULES: ReadonlyArray<readonly [string, Component]> = [
  ['tormenta', CloudLightning],
  ['nieve', CloudSnow],
  ['llovizna', CloudDrizzle],
  ['lluvia', CloudRain],
  ['calima', Haze],
  ['niebla', CloudFog],
  ['parcialmente', CloudSun],
  ['despejado', Sun],
  ['soleado', Sun],
  ['nublado', Cloud],
]

function iconFromCode(code: string | null): Component | undefined {
  if (code === null) return undefined
  const n = Number(code)
  if (!Number.isInteger(n)) return undefined
  return CODE_RANGES.find(([ranges]) =>
    ranges.some(([lo, hi]) => n >= lo && n <= hi),
  )?.[1]
}

function iconFromSummary(summary: string | null): Component | undefined {
  if (summary === null) return undefined
  const text = summary.toLowerCase()
  return KEYWORD_RULES.find(([word]) => text.includes(word))?.[1]
}

export function weatherIconFor(
  iconId: string | null,
  code: string | null,
  summary: string | null,
): Component {
  const byId = iconId === null ? undefined : ICON_BY_ID.get(iconId)
  if (byId !== undefined) return byId

  const byCode = iconFromCode(code)
  if (byCode !== undefined) return byCode

  const bySummary = iconFromSummary(summary)
  if (bySummary !== undefined) return bySummary

  if (import.meta.env.DEV) {
    console.debug('weatherIcon desconocido', iconId, code, summary)
  }
  return Cloud
}
