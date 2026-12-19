import type { Report } from './reports'
import type { IncidentDetails } from './data'
import type { Offer } from './engine'

export const shared = import.meta.env?.VITE_SHARED === '1'
export const changeEvent = 'raahat-relief-change'
type Snapshot = Record<string, unknown> & {version:number}
type PublicRow = { needs: Record<string,number>; hubId?:string; details?: Omit<IncidentDetails,'groupNeeds'>; village:string; kind:Report['kind']; lat:number; lon:number; at:string }
let board: Snapshot | undefined
let incidents: Record<string,PublicRow> = {}
let epoch = 0
let serial = Promise.resolve()
export const staffValue = (key:string) => board?.[key.split('.').pop()!]
export const publicRows = () => board ? undefined : incidents
export const ready = () => !!board
function notify() { window.dispatchEvent(new Event(changeEvent)) }

let accessToken = ''
export function setAccessToken(value:string) { accessToken = value }

export async function api(path:string, data?:unknown, headers:Record<string,string>={}) {
  if (accessToken && /^(coordinator|providers)\//.test(path)) headers.Authorization = 'Bearer '+accessToken
  const response = await fetch('/api/'+path, {
    method:data ? path.includes('/plans/') ? 'PUT' : 'POST' : 'GET',
    headers:{'Content-Type':'application/json',...headers}, cache:'no-store',
    body:data ? JSON.stringify(data) : undefined, signal:AbortSignal.timeout(20000),
  })
  if (!response.ok) throw new Error(String(response.status))
  return response.json()
}

export function sync(staff:boolean) {
  if (!shared) return
  const token = ++epoch
  board = undefined
  if (!staff) {
    try { incidents = JSON.parse(localStorage.getItem('relief.public') || '{}') } catch { incidents = {} }
  }
  let pending = false
  async function refresh() {
    if (pending || document.hidden || token !== epoch) return
    pending = true
    try {
      const result = await api(staff ? 'coordinator/board' : 'incidents')
      if (token !== epoch) return
      if (staff) {
        if (!board || result.version > board.version) board = result
      } else {
        incidents = result
        try { localStorage.setItem('relief.public', JSON.stringify(result)) } catch { /* memory only */ }
      }
      notify()
    } catch (e) {
      if (token !== epoch) return
      if (staff && String(e).includes('403')) board = undefined
      window.dispatchEvent(new Event('relief-unavailable'))
    } finally { pending = false }
  }
  notify()
  void refresh()
  const timer = setInterval(refresh,5000)
  document.addEventListener('visibilitychange',refresh)
  window.addEventListener('relief-refresh',refresh)
  return () => {
    epoch++
    board = undefined
    clearInterval(timer)
    document.removeEventListener('visibilitychange',refresh)
    window.removeEventListener('relief-refresh',refresh)
  }
}

// version: the one the value was worked out from. The server refuses it if anything was saved since.
export function update(key:string,value:unknown,iid='',version?:number) {
  const token = epoch
  const task = serial.then(async () => {
    if (!board || token !== epoch) throw Error('Session')
    const next = await api(iid ? 'coordinator/plans/'+iid : 'coordinator/incidents',{key,value,version:version ?? board.version})
    if (token === epoch && (!board || board.version < next.version)) { board = next; notify() }
  })
  serial = task.catch(() => window.dispatchEvent(new Event('relief-refresh'))).then(()=>{})
  return task
}

type Entry = {id:string; path:'reports'|'offers'; body:Record<string,unknown>; receipt:string; status:'waiting'|'received'|'reviewed'|'failed'}
async function queue(entry?:Entry):Promise<Entry[]> {
  const db = await new Promise<IDBDatabase>((resolve,reject)=>{
    const request = indexedDB.open('raahat-queue',1)
    request.onupgradeneeded = () => request.result.createObjectStore('outbox',{keyPath:'id'})
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error)
  })
  try {
    return await new Promise<Entry[]>((resolve,reject)=>{
      const tx = db.transaction('outbox',entry?'readwrite':'readonly')
      const store = tx.objectStore('outbox')
      if (entry) store.put(entry)
      const result = store.getAll()
      tx.oncomplete = () => resolve(result.result)
      tx.onabort = () => reject(tx.error)
    })
  } finally { db.close() }
}

let flushing = false
export async function flush() {
  if (!shared || flushing) return
  flushing = true
  try {
    // Oldest first: the newest report of a caller replaces their earlier figures.
    const sentAt = (row:Entry) => String(row.body.at ?? '')
    for (const item of (await queue()).sort((a,b) => sentAt(a).localeCompare(sentAt(b)))) {
      try {
        if (item.status === 'waiting') {
          await api(item.path,{...item.body,id:item.id,receipt:item.receipt})
          item.status = 'received'
          item.body = {}
          window.dispatchEvent(new Event('relief-refresh'))
        } else if (item.status === 'received' && item.path === 'reports') {
          const result = await api('reports/'+item.id+'/status',undefined,{'X-Receipt':item.receipt})
          if (result.status !== 'reviewed') continue
          item.status = 'reviewed'
        } else continue
      } catch (e) {
        if (!['Error: 422','Error: 404'].includes(String(e))) {
          if (item.status === 'waiting') break
          continue
        }
        item.status = 'failed'
      }
      await queue(item)
    }
    const rows = await queue()
    const count = (status:string) => rows.filter(row=>row.status===status).length
    window.dispatchEvent(new CustomEvent('relief-status',{detail:['waiting','received','reviewed','failed'].map(count)}))
  } finally { flushing = false }
}

export async function enqueue(path:Entry['path'], id:string, body:Record<string,unknown>) {
  if (!(await queue()).some(row=>row.id===id)) {
    await queue({path,id,body,receipt:crypto.randomUUID(),status:'waiting'})
  }
  void flush().catch(()=>{})
}

export function offerBody(o:Omit<Offer,'id'|'source'|'status'>) {
  return {incidentId:o.incidentId, place:o.place, supplier:o.from, resource:o.resource, qty:o.qty}
}
