import { kinds, RESOURCE_NAMES, villageName, type Lang, type Text } from './data.ts'
import { subjects, type Draft } from './reports.ts'
import type { Resource } from './engine'

const shelter: Record<string, Text> = {
  outdoors: { en: 'outdoors', hi: 'खुले में' }, unheated: { en: 'indoors without heating', hi: 'बिना हीटिंग के अंदर' },
  heated: { en: 'indoors with heating', hi: 'हीटिंग के साथ अंदर' },
}

/** Only facts we have, in fixed sentences. Repeat calls are already merged, so the numbers match the draft. */
export function fixedSummary(d: Draft): Text {
  const groups = subjects(d.reports)
  const vulnerable = groups.reduce((sum, g) => sum + g.vulnerable, 0)
  const where = Object.keys(shelter).map(e => ({ e, n: groups.filter(g => g.exposure === e).reduce((sum, g) => sum + g.people, 0) })).filter(x => x.n)
  const needs = (lang: Lang) => Object.entries(d.needs).map(([r, n]) => n + ' ' + RESOURCE_NAMES[r as Resource][lang]).join(', ')
  return {
    en: `${kinds[d.kind].en} in ${d.village}. ${d.people} people in ${groups.length} ${groups.length === 1 ? 'group' : 'groups'}`
      + `${vulnerable ? `, ${vulnerable} of them vulnerable` : ''}: ${where.map(x => `${x.n} ${shelter[x.e].en}`).join(', ')}. They need ${needs('en')}.`,
    hi: `${villageName(d.village, 'hi')} में ${kinds[d.kind].hi}। ${groups.length} समूह में ${d.people} लोग`
      + `${vulnerable ? `, इनमें ${vulnerable} ज़्यादा जोखिम में` : ''}: ${where.map(x => `${x.n} ${shelter[x.e].hi}`).join(', ')}। ज़रूरत: ${needs('hi')}।`,
  }
}
