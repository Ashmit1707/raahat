import { enqueue, shared } from '../relief/shared'
import { useEffect, useState } from 'react'
import { ArrowLeft, ShieldAlert } from 'lucide-react'
import { newDraft, places, readDraft, saveDraft, type Draft } from './drafts'
import { INCIDENTS, kinds, RESOURCE_NAMES, submitReport, villageName, type Lang } from '../relief/data'
import type { Resource } from '../relief/engine'
import '../relief/relief.css'

const resources = Object.keys(RESOURCE_NAMES) as Resource[]
const exposure = {
  outdoors: ['Outdoors', 'खुले में'], unheated: ['Indoors without heating', 'बिना हीटिंग के अंदर'],
  heated: ['Indoors with heating', 'हीटिंग के साथ अंदर'],
}

function restore(saved = newDraft()): Draft {
  const key = saved.supply === 'heated_shelter' ? 'shelter' : saved.supply
  return { ...saved, requestId: saved.requestId ?? crypto.randomUUID(),
    quantities: saved.quantities ?? (key ? { [key]: saved.quantity } : {}) }
}

export default function Request({ lang }: { lang: Lang }) {
  const hi = lang === 'hi'
  const t = (en:string, hindi:string) => hi ? hindi : en
  const [d,set] = useState<Draft>(newDraft)
  const [step,stage] = useState<'safe'|'danger'|'form'|'review'|'done'>('safe')
  const [busy,wait] = useState(true)
  const [error,fail] = useState(false)
  const [saved,mark] = useState(false)
  useEffect(() => {
    let active = true
    readDraft('request').then(value => {
      if (active) set(restore(value))
    }).catch(() => { if (active) { set(restore()); fail(true) } })
      .finally(() => { if (active) wait(false) })
    return () => { active = false }
  }, [])
  function change(patch: Partial<Draft>) {
    set({...d,...patch}); mark(false); fail(false)
  }
  const needs = Object.fromEntries(resources.filter(r => Number(d.quantities?.[r]) > 0).map(r => [r,Number(d.quantities?.[r])]))
  const quantities = Object.keys(needs).map(r => needs[r] + ' ' + RESOURCE_NAMES[r as Resource][lang]).join(' · ')
  const label = (key: string) => key === 'people' ? t('People in your group','समूह में लोग')
    : key === 'vulnerable' ? t('Of these, how many are vulnerable?','इनमें कितने अधिक जोखिम में हैं?') : RESOURCE_NAMES[key as Resource][lang]
  async function persist(submit: boolean) {
    if (busy || step !== (submit ? 'review' : 'form')) return
    wait(true); fail(false)
    try {
      await saveDraft('request', d)
      if (!submit) { mark(true); return }
      if (!d.place || !d.kind || !d.exposure || !d.requestId || !quantities) return
      const {lat,lon} = INCIDENTS[places.indexOf(d.place)]
      if (shared) await enqueue('reports',d.requestId,{village:d.place,kind:d.kind,exposure:d.exposure,
        people:Number(d.people),vulnerable:Number(d.vulnerable),needs,lang,at:new Date().toISOString()})
      else submitReport({ id:d.requestId, subject:d.requestId, at:new Date().toISOString(), lat,lon,
        village:d.place, kind:d.kind, exposure:d.exposure, people:Number(d.people), vulnerable:Number(d.vulnerable),
        needs, language: hi ? {en:'Hindi',hi:'हिंदी'} : {en:'English',hi:'अंग्रेज़ी'},
        summary:{ en: d.place + ' · ' + kinds[d.kind].en + ' · ' + exposure[d.exposure][0],
          hi: villageName(d.place,'hi') + ' · ' + kinds[d.kind].hi + ' · ' + exposure[d.exposure][1] },
      })
      stage('done')
      await saveDraft('request', newDraft())
    } catch { fail(true) } finally { wait(false) }
  }
  const choose = t('Choose…','चुनें…')
  return <section className="rl-page rl-request" lang={lang}>
    <a href="#home" className="rl-back"><ArrowLeft size={18}/>{t('Incidents','घटनाएँ')}</a>
    <h1>{t('Request relief','राहत माँगें')}</h1>
    <div className="rl-panel" key={step}>
      {step === 'safe' && <>
        <h2>{t('Is anyone in immediate danger?','क्या कोई तत्काल ख़तरे में है?')}</h2>
        <button className="rl-btn rl-emergency" onClick={() => stage('danger')}><ShieldAlert/>{t('Yes, emergency','हाँ, आपात स्थिति')}</button>
        <button disabled={busy} className="rl-btn" onClick={() => stage('form')}>{t('No, routine relief','नहीं, सामान्य राहत')}</button>
      </>}
      {step === 'danger' && <>
        <h2>{t('Call 112 for emergencies or 108 for an ambulance.','आपात स्थिति में 112 या एम्बुलेंस के लिए 108 पर कॉल करें।')}</h2>
        <p>{t('This app cannot contact responders.','यह ऐप बचाव दल से संपर्क नहीं कर सकता।')}</p>
        <button className="rl-btn" onClick={() => stage('safe')}>{t('Back','वापस')}</button>
      </>}
      {step === 'form' && <form onSubmit={e => {e.preventDefault(); if (quantities) {stage('review'); window.scrollTo(0,0)}}}>
        <h2>{t('Your group','आपका समूह')}</h2>
        <label className="rl-field">{t('Village','गाँव')}
          <select required value={d.place} onChange={e => change({place:e.target.value as Draft['place']})}>
            <option value="">{choose}</option>{places.map(v => <option key={v} value={v}>{villageName(v,lang)}</option>)}
          </select></label>
        <label className="rl-field">{t('What happened?','क्या हुआ?')}
          <select required value={d.kind ?? ''} onChange={e => change({kind:e.target.value as Draft['kind']})}>
            <option value="">{choose}</option>{Object.entries(kinds).map(([key,v]) => <option key={key} value={key}>{v[lang]}</option>)}
          </select></label>
        <label className="rl-field">{t('Where is the group now?','समूह अभी कहाँ है?')}
          <select required value={d.exposure ?? ''} onChange={e => change({exposure:e.target.value as Draft['exposure']})}>
            <option value="">{choose}</option>{Object.entries(exposure).map(([key,v]) => <option key={key} value={key}>{v[hi?1:0]}</option>)}
          </select></label>
        {(['people','vulnerable'] as const).map(k => <label className="rl-field" key={k}>{label(k)}
          <input required type="number" inputMode="numeric" min={k==='people'?1:0} max={k==='people'?999:Number(d.people || 999)}
            value={d[k] ?? ''} onChange={e => change({[k]:e.target.value})}/></label>)}
        <h2>{t('What do you need?','क्या चाहिए?')}</h2>
        <p>{t('Enter at least one quantity.','कम से कम एक मात्रा भरें।')}</p>
        {resources.map(r => <label key={r} className="rl-field">{label(r)}
          <input type="number" inputMode="numeric" min={0} max={999} placeholder="0" value={d.quantities?.[r] ?? ''}
            onChange={e => change({quantities:{...d.quantities,[r]:e.target.value}})}/></label>)}
        <button disabled={busy || !quantities} className="rl-btn">{t('Review request','जानकारी जाँचें')}</button>
        <button disabled={busy} type="button" className="rl-btn rl-btn--light" onClick={() => persist(false)}>{t('Save private draft','निजी ड्राफ़्ट सहेजें')}</button>
        {saved && <p role="status">{t('Saved on this device. Unsent.','इस डिवाइस पर सहेजा। भेजा नहीं गया।')}</p>}
      </form>}
      {step === 'review' && <>
        <h2>{t('Review request','जानकारी जाँचें')}</h2>
        <p>{villageName(d.place,lang)} · {d.kind && kinds[d.kind][lang]} · {d.exposure && exposure[d.exposure][hi?1:0]}</p>
        <p>{label('people')} · {d.people}<br/>{label('vulnerable')} · {d.vulnerable}</p>
        <strong>{quantities}</strong>
        <p>{shared ? t('Check the receipt above before leaving.','जाने से पहले ऊपर स्थिति जाँचें।') : t('Only coordinators on this browser can review your request.','केवल इसी ब्राउज़र के समन्वयक अनुरोध देख सकते हैं।')}</p>
        <button disabled={busy} className="rl-btn" onClick={() => persist(true)}>{shared ? t('Send request','अनुरोध भेजें') : t('Submit to local drill','स्थानीय अभ्यास में दर्ज करें')}</button>
        <button disabled={busy} className="rl-btn rl-btn--light" onClick={() => stage('form')}>{t('Edit details','जानकारी बदलें')}</button>
      </>}
      {step === 'done' && <h2 role="status">{shared ? t('Request saved. Check delivery status above.','अनुरोध सहेजा गया। ऊपर स्थिति जाँचें।') : t('Recorded on this device for coordinator review. Nothing was sent.','समन्वयक की समीक्षा के लिए इस डिवाइस पर दर्ज हुआ। कुछ भेजा नहीं गया।')}</h2>}
      {error && <p role="alert">{t('Device storage error. Check your draft.','डिवाइस में त्रुटि। ड्राफ़्ट जाँचें।')}</p>}
    </div>
  </section>
}
