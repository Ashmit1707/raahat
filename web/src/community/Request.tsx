import { enqueue, shared } from '../relief/shared'
import { useEffect, useState } from 'react'
import { ArrowLeft, ShieldAlert, Phone, MessageSquare } from 'lucide-react'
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
  const channel = d.channel === 'sms' ? t('SMS','एसएमएस') : t('Call','कॉल')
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
      if (shared) await enqueue('reports',d.requestId,{channel:d.channel,caller:d.caller,another:!!d.caller && d.anotherFor === d.caller,village:d.place,kind:d.kind,exposure:d.exposure,
        people:Number(d.people),vulnerable:Number(d.vulnerable),needs,lang,at:new Date().toISOString()})
      else submitReport({ id:d.requestId, subject:d.requestId, caller:d.caller, at:new Date().toISOString(), lat,lon,
        village:d.place, kind:d.kind, exposure:d.exposure, people:Number(d.people), vulnerable:Number(d.vulnerable),
        needs, language: hi ? {en:'Hindi',hi:'हिंदी'} : {en:'English',hi:'अंग्रेज़ी'},
        summary:{ en: (d.channel === 'sms' ? 'SMS' : 'Call') + ' · ' + d.place + ' · ' + kinds[d.kind].en + ' · ' + exposure[d.exposure][0],
          hi: (d.channel === 'sms' ? 'एसएमएस' : 'कॉल') + ' · ' + villageName(d.place,'hi') + ' · ' + kinds[d.kind].hi + ' · ' + exposure[d.exposure][1] },
      }, !!d.caller && d.anotherFor === d.caller)
      stage('done')
      await saveDraft('request', newDraft())
    } catch { fail(true) } finally { wait(false) }
  }
  const choose = t('Choose…','चुनें…')
  return <section className="rl-page rl-request" lang={lang}>
    <a href="#home" className="rl-back"><ArrowLeft size={18}/>{t('Incidents','घटनाएँ')}</a>
    <h1>{t('Report an incident','घटना की सूचना दें')}</h1>
    <div className="rl-panel" key={step}>
      {step === 'safe' && <>
        <h2>{t('Is anyone in immediate danger?','क्या कोई तत्काल ख़तरे में है?')}</h2>
        <button className="rl-btn rl-emergency" onClick={() => stage('danger')}><ShieldAlert/>{t('Yes, emergency','हाँ, आपात स्थिति')}</button>
        <h2>{t('Safe but need supplies?','सुरक्षित हैं पर सामान चाहिए?')}</h2>
        <p>{t('Try the Raahat helpline. Both options simulate a report to the same number. No real call or text is sent.','राहत हेल्पलाइन का अभ्यास करें। दोनों विकल्प एक ही नंबर के लिए हैं। असली कॉल या संदेश नहीं जाएगा।')}</p>
        <button disabled={busy} className="rl-btn" onClick={() => {change({channel:'call'}); stage('form')}}><Phone size={18}/>{t('Simulate a call','कॉल का अभ्यास करें')}</button>
        <button disabled={busy} className="rl-btn rl-btn--light" onClick={() => {change({channel:'sms'}); stage('form')}}><MessageSquare size={18}/>{t('Simulate an SMS','एसएमएस का अभ्यास करें')}</button>
        {d.place && <p>{t('Your saved details will be filled in.','सहेजी हुई जानकारी अपने आप भर जाएगी।')}</p>}
      </>}
      {step === 'danger' && <>
        <h2>{t('Call 112 for emergencies or 108 for an ambulance.','आपात स्थिति में 112 या एम्बुलेंस के लिए 108 पर कॉल करें।')}</h2>
        <p>{t('This app cannot contact responders.','यह ऐप बचाव दल से संपर्क नहीं कर सकता।')}</p>
        <button className="rl-btn" onClick={() => stage('safe')}>{t('Back','वापस')}</button>
      </>}
      {step === 'form' && <form onSubmit={e => {e.preventDefault(); if (quantities) {stage('review'); window.scrollTo(0,0)}}}>
        <h2>{d.channel === 'sms' ? t('Compose an SMS','एसएमएस लिखें') : t('Answer the operator','ऑपरेटर को जवाब दें')}</h2>
        <p>{t('Include only your group. Raahat groups nearby reports of the same incident for a coordinator to review.','सिर्फ़ अपने समूह की जानकारी दें। समन्वयक को एक ही घटना की आस-पास की रिपोर्ट एक साथ दिखेंगी।')}</p>
        <label className="rl-field">{t('Pretend phone number (10 digits, do not use a real one)','काल्पनिक फ़ोन नंबर (10 अंक, असली नंबर न डालें)')}
          <input required type="tel" inputMode="numeric" pattern="[0-9]{10}" maxLength={10} autoComplete="off" placeholder="9000000001"
            value={d.caller ?? ''} onChange={e => change({caller:e.target.value})}/>
          <small>{d.caller && d.anotherFor === d.caller ? t('This will be recorded as a different group.','इसे अलग समूह के रूप में दर्ज किया जाएगा।')
            : t('A new report from the same number and village updates the earlier one.','इसी नंबर और गाँव से नई रिपोर्ट पिछली जानकारी को अपडेट करती है।')}</small></label>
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
        <button disabled={busy} type="button" className="rl-btn rl-btn--light" onClick={() => stage('safe')}>{t('Change reporting method','तरीका बदलें')}</button>
        {saved && <p role="status">{t('Saved on this device. Unsent.','इस डिवाइस पर सहेजा। भेजा नहीं गया।')}</p>}
      </form>}
      {step === 'review' && <>
        <h2>{channel} · {d.caller} · {t('Review report','रिपोर्ट जाँचें')}</h2>
        <p>{villageName(d.place,lang)} · {d.kind && kinds[d.kind][lang]} · {d.exposure && exposure[d.exposure][hi?1:0]}</p>
        <p>{label('people')} · {d.people}<br/>{label('vulnerable')} · {d.vulnerable}</p>
        <strong>{quantities}</strong>
        <p>{t('Drill only. A coordinator reviews reports before donors can offer supplies.','केवल अभ्यास। समन्वयक की समीक्षा के बाद ही दानदाता सामान दे सकते हैं।')}</p>
        <button disabled={busy} className="rl-btn" onClick={() => persist(true)}>{t('Submit simulated report','अभ्यास रिपोर्ट दर्ज करें')}</button>
        <button disabled={busy} className="rl-btn rl-btn--light" onClick={() => stage('form')}>{t('Edit details','जानकारी बदलें')}</button>
      </>}
      {step === 'done' && <>
        <h2 role="status">{t('Report saved','रिपोर्ट सहेजी गई')}</h2>
        <p>{shared ? t('Check delivery status above. Once the coordinator publishes the incident, donors can see what your group needs.','ऊपर स्थिति देखें। समन्वयक के घटना प्रकाशित करने पर दानदाता आपकी ज़रूरतें देख सकेंगे।') : t('Only coordinators on this browser can review your report.','इसी ब्राउज़र में समन्वयक रिपोर्ट देख सकते हैं।')}</p>
        <a className="rl-btn" href="#home">{t('View incidents','घटनाएँ देखें')}</a>
        <button className="rl-btn rl-btn--light" disabled={busy} onClick={() => {set({...restore(),caller:d.caller,anotherFor:d.caller}); stage('safe')}}>{t('Report for another group','दूसरे समूह की रिपोर्ट करें')}</button>
      </>}
      {error && <p role="alert">{t('Device storage error. Check your draft.','डिवाइस में त्रुटि। ड्राफ़्ट जाँचें।')}</p>}
    </div>
  </section>
}
