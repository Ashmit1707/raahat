import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { ArrowLeft, CheckCircle2, ShieldAlert, Save } from 'lucide-react'
import { newDraft, places, readDraft, saveDraft, supplies } from './drafts'
import type { Draft, Mode } from './drafts'
import './community.css'

const copy = {
  en: {
    home: 'Back to home', scenario: 'Sonamarg snowfall simulation · −6°C',
    request: 'Request relief', offer: 'Offer relief',
    requestIntro: 'Describe what you need for this fictional winter relief exercise.',
    offerIntro: 'Describe what you can provide for this fictional winter relief exercise.',
    emergency: 'Is anyone in immediate danger?',
    danger: 'Yes, emergency', safe: 'No, routine relief',
    dangerTitle: 'Seek emergency help now',
    dangerText: 'For immediate danger in a real emergency, contact 112 or 108. This demo cannot dispatch help.',
    return: 'Change emergency answer',
    supply: 'Relief type', place: 'Location', quantity: 'Quantity',
    blankets: 'Blankets', meals: 'Meals', heated_shelter: 'Heated shelter',
    Sonamarg: 'Sonamarg', Gund: 'Gund', Kangan: 'Kangan',
    select: 'Choose a location', units: 'Number of blankets', portions: 'Number of meals', spaces: 'Number of people',
    amount: 'Enter a whole number from 1 to 999.',
    required: 'Choose a relief type and location.',
    answer: 'Answer the emergency question first.',
    review: 'Review details', edit: 'Edit details', save: 'Save local draft',
    reviewTitle: 'Review your details', reviewText: 'Check the fictional details before saving this demo record.',
    confirm: 'Confirm demo record',
    done: 'Demo record saved', doneText: 'Your details are saved on this device only. No request or offer has been sent.',
    saved: 'Saved locally · Unsent', unsaved: 'Unsaved changes · Unsent',
    failed: 'Could not save on this device. Please try again.', loading: 'Loading local draft…',
    readFailed: 'Could not load the saved draft. You can enter new details.',
  },
  hi: {
    home: 'मुख्य पृष्ठ पर वापस', scenario: 'सोनमर्ग में बर्फ़बारी का अभ्यास · −6°C',
    request: 'राहत माँगें', offer: 'राहत दें',
    requestIntro: 'सर्दियों में राहत के इस काल्पनिक अभ्यास के लिए अपनी ज़रूरत बताएँ।',
    offerIntro: 'सर्दियों में राहत के इस काल्पनिक अभ्यास में आप क्या दे सकते हैं, बताएँ।',
    emergency: 'क्या किसी को तत्काल ख़तरा है?',
    danger: 'हाँ, आपात स्थिति', safe: 'नहीं, सामान्य राहत',
    dangerTitle: 'तुरंत आपात सहायता लें',
    dangerText: 'वास्तविक आपात स्थिति में तत्काल ख़तरा हो तो 112 या 108 पर संपर्क करें। यह अभ्यास सहायता नहीं भेज सकता।',
    return: 'आपात स्थिति का जवाब बदलें',
    supply: 'राहत का प्रकार', place: 'स्थान', quantity: 'मात्रा',
    blankets: 'कंबल', meals: 'भोजन', heated_shelter: 'गर्म आश्रय',
    Sonamarg: 'सोनमर्ग', Gund: 'गुंड', Kangan: 'कंगन',
    select: 'स्थान चुनें', units: 'कंबलों की संख्या', portions: 'भोजन की संख्या', spaces: 'लोगों की संख्या',
    amount: '1 से 999 तक पूर्ण संख्या भरें।',
    required: 'राहत का प्रकार और स्थान चुनें।',
    answer: 'पहले आपात स्थिति के प्रश्न का जवाब दें।',
    review: 'जानकारी जाँचें', edit: 'जानकारी बदलें', save: 'ड्राफ़्ट सहेजें',
    reviewTitle: 'अपनी जानकारी जाँचें', reviewText: 'अभ्यास का रिकॉर्ड सहेजने से पहले काल्पनिक जानकारी जाँचें।',
    confirm: 'अभ्यास का रिकॉर्ड सहेजें',
    done: 'अभ्यास का रिकॉर्ड सहेजा गया', doneText: 'जानकारी सिर्फ़ इस डिवाइस पर सहेजी गई है। कोई अनुरोध या पेशकश भेजी नहीं गई है।',
    saved: 'डिवाइस पर सहेजा गया · भेजा नहीं गया', unsaved: 'बदलाव सहेजे नहीं गए · भेजा नहीं गया',
    failed: 'इस डिवाइस पर सहेज नहीं सके। फिर कोशिश करें।', loading: 'ड्राफ़्ट लोड हो रहा है…',
    readFailed: 'सहेजा हुआ ड्राफ़्ट नहीं मिला। आप नई जानकारी भर सकते हैं।',
  },
}

export default function CommunityForm({ lang, mode }: { lang: 'en' | 'hi'; mode: Mode }) {
  const t = copy[lang]
  // Only people asking for help are screened for danger; contributors go straight to their offer.
  const screened = mode === 'request'
  const [draft, setDraft] = useState<Draft>(newDraft)
  const [emergency, setEmergency] = useState<'' | 'yes' | 'no'>(screened ? '' : 'no')
  const [stage, setStage] = useState<'form' | 'review' | 'done'>('form')
  const [saved, setSaved] = useState(false)
  const [busy, setBusy] = useState(true)
  const [error, setError] = useState<keyof typeof t | ''>('')

  useEffect(() => {
    let active = true
    setBusy(true)
    readDraft(mode).then((record) => {
      if (!active) return
      setDraft(record ?? newDraft())
      setSaved(Boolean(record))
      setEmergency(mode === 'request' ? '' : 'no')
      setStage('form')
      setError('')
    }).catch(() => {
      if (active) setError('readFailed')
    }).finally(() => {
      if (active) setBusy(false)
    })
    return () => { active = false }
  }, [mode])

  function update(field: 'supply' | 'place' | 'quantity', value: string) {
    setDraft(previous => ({ ...previous, [field]: value, confirmed: false }))
    setSaved(false)
    setError('')
  }

  const quantityLabel = draft.supply === 'blankets' ? t.units
    : draft.supply === 'meals' ? t.portions
      : draft.supply === 'heated_shelter' ? t.spaces : t.quantity

  function validate() {
    if (emergency !== 'no') {
      setError('answer')
      return false
    }
    if (!draft.supply || !draft.place) {
      setError('required')
      return false
    }
    if (!/^\d+$/.test(draft.quantity) || Number(draft.quantity) < 1 || Number(draft.quantity) > 999) {
      setError('amount')
      return false
    }
    setError('')
    return true
  }

  function review(event: FormEvent) {
    event.preventDefault()
    if (validate()) setStage('review')
  }

  async function persist(confirmed: boolean) {
    if (emergency !== 'no' || busy || (confirmed && !validate())) return
    setBusy(true)
    setError('')
    const next = { ...draft, confirmed }
    try {
      await saveDraft(mode, next)
      setDraft(next)
      setSaved(true)
      if (confirmed) setStage('done')
    } catch {
      setError('failed')
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="community-flow" lang={lang}>
      <a className="community-back" href="#home"><ArrowLeft size={18} aria-hidden="true" /> {t.home}</a>
      <header className="community-header">
        <h1>{t[mode]}</h1>
        <p className="community-intro">{mode === 'request' ? t.requestIntro : t.offerIntro}</p>
        <p className="community-scenario">{t.scenario}</p>
      </header>
      {busy && stage === 'form' && !draft.supply ? <p role="status">{t.loading}</p> : stage === 'form' ? (
        <form onSubmit={review} noValidate>
          {screened && (
            <fieldset disabled={busy} className="community-fieldset">
              <legend>{t.emergency}</legend>
              <div className="community-choices">
                {(['yes', 'no'] as const).map(value => (
                  <label key={value} className={emergency === value ? 'community-selected' : ''}>
                    <input type="radio" name={mode + '-emergency'} checked={emergency === value} onChange={() => { setEmergency(value); setError('') }} />
                    {value === 'yes' ? t.danger : t.safe}
                  </label>
                ))}
              </div>
            </fieldset>
          )}
          {emergency === 'yes' ? (
            <div className="community-danger" role="alert">
              <ShieldAlert size={26} aria-hidden="true" />
              <h2>{t.dangerTitle}</h2>
              <p>{t.dangerText}</p>
              <button type="button" className="community-secondary" onClick={() => setEmergency('')}>{t.return}</button>
            </div>
          ) : emergency === 'no' ? (
            <>
              <fieldset className="community-fieldset" disabled={busy}>
                <legend>{t.supply}</legend>
                <div className="community-choices">
                  {supplies.map(supply => (
                    <label key={supply} className={draft.supply === supply ? 'community-selected' : ''}>
                      <input type="radio" name={mode + '-supply'} checked={draft.supply === supply} onChange={() => update('supply', supply)} />
                      {t[supply]}
                    </label>
                  ))}
                </div>
              </fieldset>
              <fieldset className="community-fieldset community-details" disabled={busy}>
                <label>{t.place}
                  <select value={draft.place} onChange={event => update('place', event.target.value)}>
                    <option value="">{t.select}</option>
                    {places.map(place => <option key={place} value={place}>{t[place]}</option>)}
                  </select>
                </label>
                <label>{quantityLabel}
                  <input type="text" inputMode="numeric" value={draft.quantity} onChange={event => update('quantity', event.target.value)} />
                </label>
              </fieldset>
              <div className="community-actions">
                <button type="submit" className="community-primary" disabled={busy}>{t.review}</button>
                <button type="button" className="community-secondary" disabled={busy} onClick={() => persist(false)}><Save size={18} aria-hidden="true" />{t.save}</button>
              </div>
            </>
          ) : null}
        </form>
      ) : (
        <div className="community-review">
          {stage === 'done' && <CheckCircle2 size={32} aria-hidden="true" />}
          <h2>{stage === 'done' ? t.done : t.reviewTitle}</h2>
          <p>{stage === 'done' ? t.doneText : t.reviewText}</p>
          <dl>
            <div><dt>{t.supply}</dt><dd>{draft.supply && t[draft.supply]}</dd></div>
            <div><dt>{t.place}</dt><dd>{draft.place && t[draft.place]}</dd></div>
            <div><dt>{quantityLabel}</dt><dd>{draft.quantity}</dd></div>
          </dl>
          <div className="community-actions">
            {stage === 'review' && <button type="button" disabled={busy} className="community-primary" onClick={() => persist(true)}>{t.confirm}</button>}
            <button type="button" className="community-secondary" disabled={busy} onClick={() => setStage('form')}>{t.edit}</button>
          </div>
        </div>
      )}
      {error && <p role="alert" className="community-error">{t[error]}</p>}
      <p role="status" className="community-status">{saved ? t.saved : t.unsaved}</p>
    </section>
  )
}
