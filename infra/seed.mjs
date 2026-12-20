// Writes the fictional Sonamarg, Gund and Kangan demo seed for the cloud Lambda. Same data start.mjs uses locally.
import { writeFileSync } from 'node:fs'
import { SEED_REPORTS } from '../web/src/relief/seedReports.ts'
import { INCIDENTS, SEED_OFFERS, GROUPS, GROUP_LABELS, CALLS } from '../web/src/relief/data.ts'

writeFileSync(process.argv[2], JSON.stringify({incidents:INCIDENTS.map(i=>i.id),groups:GROUPS,offers:SEED_OFFERS,labels:GROUP_LABELS,calls:CALLS,reports:SEED_REPORTS}))
