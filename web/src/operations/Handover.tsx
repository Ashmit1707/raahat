import { useEffect, useRef, useState, type FormEvent } from 'react';
import { Check, Minus, Plus, RotateCcw, TriangleAlert } from 'lucide-react';
import { checkHandover, HANDOVER_CODE, HANDOVER_EXPECTED, type HandoverResult } from './planDemo';
import { opsCopy, type Lang } from './copy';
import './operations.css';

export default function Handover({ lang }: { lang: Lang }) {
  const t = opsCopy[lang].ho;
  const [code, setCode] = useState('');
  const [qty, setQty] = useState(0);
  const [result, setResult] = useState<HandoverResult | null>(null);
  const againRef = useRef<HTMLButtonElement>(null);
  const settled = result !== null && result.kind !== 'mismatch';
  const mismatch = result?.kind === 'mismatch';

  useEffect(() => {
    if (settled) againRef.current?.focus();
  }, [settled]);

  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setResult(checkHandover(code, qty));
  }

  function restart() {
    setCode('');
    setQty(0);
    setResult(null);
  }

  return (
    <div className="ops" lang={lang}>
      <header className="ops-head">
        <p className="ops-tag">{lang === 'hi' ? 'अलग अभ्यास · वितरण योजना से जुड़ा नहीं है' : 'Standalone drill · Independent of the distribution plan'}</p>
        <h1>{t.title}</h1>
        <p className="ops-cond"><strong>{t.route}</strong><br />{t.expect(HANDOVER_EXPECTED)}</p>
        <a className="ops-link" href="#dashboard">{t.back}</a>
      </header>

      <div className="ops-ho">
        <section className="ops-sender" aria-labelledby="ops-sender-h">
          <h2 id="ops-sender-h">{t.senderTitle}</h2>
          <p className="ops-code" role="img" aria-label={`${t.codeAria} ${HANDOVER_CODE.split('').join(' ')}`}>
            {HANDOVER_CODE.split('').map((d, i) => <span key={i} aria-hidden="true">{d}</span>)}
          </p>
          <p className="ops-sender__hint">{t.senderHint}</p>
        </section>

        <section className="ops-receiver" aria-labelledby="ops-receiver-h">
          <h2 id="ops-receiver-h">{t.receiverTitle}</h2>
          <form onSubmit={submit} noValidate>
            <div className="ops-field">
              <label htmlFor="ops-code-in">{t.codeLabel}</label>
              <input
                id="ops-code-in"
                className="ops-input"
                inputMode="numeric"
                autoComplete="off"
                maxLength={4}
                value={code}
                disabled={settled}
                aria-invalid={mismatch}
                aria-describedby={mismatch ? 'ops-ho-result' : 'ops-code-hint'}
                onChange={(e) => {
                  setCode(e.target.value.replace(/\D/g, '').slice(0, 4));
                  if (mismatch) setResult(null);
                }}
              />
              <span id="ops-code-hint" className="ops-hint">{t.codeHint}</span>
            </div>

            <div className="ops-field" role="group" aria-labelledby="ops-count-l">
              <span id="ops-count-l" className="ops-label">{t.countLabel}</span>
              <div className="ops-stepper">
                <button type="button" className="ops-btn ops-btn--quiet ops-btn--icon" aria-label={t.less} disabled={settled} onClick={() => setQty((q) => Math.max(0, q - 1))}>
                  <Minus size={20} aria-hidden="true" />
                </button>
                <output aria-live="polite">{qty}</output>
                <button type="button" className="ops-btn ops-btn--quiet ops-btn--icon" aria-label={t.more} disabled={settled} onClick={() => setQty((q) => Math.min(HANDOVER_EXPECTED, q + 1))}>
                  <Plus size={20} aria-hidden="true" />
                </button>
                <span className="ops-hint">{t.of(HANDOVER_EXPECTED)}</span>
              </div>
            </div>

            {settled ? (
              <button ref={againRef} type="button" className="ops-btn ops-btn--quiet" onClick={restart}>
                <RotateCcw size={18} aria-hidden="true" />
                {t.again}
              </button>
            ) : (
              <button type="submit" className="ops-btn ops-btn--primary">{t.confirm}</button>
            )}
          </form>

          <div id="ops-ho-result" aria-live="polite">
            {result?.kind === 'mismatch' && (
              <p className="ops-result ops-result--error"><TriangleAlert size={20} aria-hidden="true" />{t.mismatch}</p>
            )}
            {result?.kind === 'full' && (
              <p className="ops-result ops-result--ok"><Check size={20} aria-hidden="true" />{t.full(result.qty)}</p>
            )}
            {result?.kind === 'short' && (
              <p className="ops-result ops-result--short"><TriangleAlert size={20} aria-hidden="true" />{t.short(result.qty, result.missing)}</p>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
