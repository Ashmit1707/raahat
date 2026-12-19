export const supplies = ['blankets', 'meals', 'heated_shelter'] as const
export const places = ['Sonamarg', 'Gund', 'Kangan'] as const

export type Mode = 'request' | 'offer'
export type Draft = {
  supply: (typeof supplies)[number] | ''
  place: (typeof places)[number] | ''
  quantity: string
  confirmed: boolean
  requestId?: string
  channel?: 'call' | 'sms'
  caller?: string
  anotherFor?: string // the number whose next report is about a different group
  kind?: import('../relief/reports').Kind
  exposure?: import('../relief/engine').Exposure
  people?: string
  vulnerable?: string
  quantities?: Partial<Record<import('../relief/engine').Resource,string>>
}

const emptyDraft: Draft = { supply: '', place: '', quantity: '', confirmed: false }

export function newDraft(): Draft {
  return { ...emptyDraft }
}

function openDatabase(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open('raahat-community', 1)
    request.onupgradeneeded = () => request.result.createObjectStore('drafts')
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error)
  })
}

export async function readDraft(mode: Mode): Promise<Draft | undefined> {
  const db = await openDatabase()
  try {
    return await new Promise<Draft | undefined>((resolve, reject) => {
      const request = db.transaction('drafts').objectStore('drafts').get(mode)
      request.onsuccess = () => resolve(request.result)
      request.onerror = () => reject(request.error)
    })
  } finally {
    db.close()
  }
}

export async function saveDraft(mode: Mode, draft: Draft): Promise<void> {
  const db = await openDatabase()
  try {
    await new Promise<void>((resolve, reject) => {
      const transaction = db.transaction('drafts', 'readwrite')
      transaction.objectStore('drafts').put(draft, mode)
      transaction.oncomplete = () => resolve()
      transaction.onabort = () => reject(transaction.error)
      transaction.onerror = () => reject(transaction.error)
    })
  } finally {
    db.close()
  }
}
