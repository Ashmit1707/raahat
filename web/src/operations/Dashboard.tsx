import { useEffect, useReducer, useState } from 'react';
import { ArrowRight, Check, RotateCcw, Snowflake, TriangleAlert } from 'lucide-react';
import {
  actionFor,
  driverBlanketShortage,
  familyBlankets,
  groups,
  hubState,
  loadStep,
  planLines,
  saveStep,
  reduce,
  stepOrder,
  type HubId,
  type Step,
} from './planDemo';
import { opsCopy, type Lang, type OpsCopy } from './copy';
import './operations.css';

const hubOrder: HubId[] = ['shop3', 'hall', 'shelter', 'kitchen', 'shop7'];

// Pin positions on the 360x200 map.
const pins: Record<HubId, [number, number]> = {
  shop3: [280, 56],
  hall: [146, 100],
  shelter: [172, 100],
  kitchen: [32, 132],
  shop7: [58, 132],
};

const logTimes: Record<Exclude<Step, 'draft'>, string> = {
  approved: '06:10',
  mealsDelivered: '06:55',
  cancelled: '07:20',
  rerouted: '07:24',
  sourcing: '07:41',
  closed: '07:48',
};

function RouteMap({ step, t }: { step: Step; t: OpsCopy }) {
  return (
    <figure className="ops-map">
      <svg viewBox="0 0 360 200" role="img" aria-labelledby="ops-map-title ops-map-desc">
        <title id="ops-map-title">{t.mapTitle}</title>
        <desc id="ops-map-desc">{t.mapDesc}</desc>
        <path className="ops-map__ridge" d="M0 0H360V34L322 12L286 40L246 14L204 48L166 20L128 52L84 26L44 58L0 38Z" />
        <path className="ops-map__ridge ops-map__ridge--low" d="M0 200V184L46 166L92 186L140 162L196 182L246 156L300 174L360 148V200Z" />
        <path className="ops-map__river" d="M0 168C60 166 96 140 146 136S236 112 276 92S334 62 360 56" />
        <path className="ops-map__road" d="M18 156C66 152 104 128 160 124S250 98 292 78" />
        <path className="ops-map__closed" d="M292 78C314 68 332 56 352 44" />
        <path className="ops-map__x" d="M317 57L327 67M327 57L317 67" />
        <text className="ops-map__place" x="10" y="178">{t.places.kangan}</text>
        <text className="ops-map__place" x="146" y="148">{t.places.gund}</text>
        <text className="ops-map__place" x="252" y="104">{t.places.sonamarg}</text>
        <text className="ops-map__place ops-map__place--closed" x="300" y="34">{t.places.zojila}</text>
        {hubOrder.map((h) => {
          const s = hubState(h, step);
          if (s === 'hidden') return null;
          const [x, y] = pins[h];
          return (
            <g key={h} className={`ops-pin ops-pin--${s}`} transform={`translate(${x} ${y})`}>
              <rect x="-11" y="-11" width="22" height="22" rx="3" />
              <text y="4" textAnchor="middle">{t.pinMark[h]}</text>
            </g>
          );
        })}
      </svg>
      <figcaption className="ops-legend">
        <span><i aria-hidden="true" />{t.roadOpen}</span>
        <span><i className="is-closed" aria-hidden="true" />{t.roadClosed}</span>
      </figcaption>
    </figure>
  );
}

export default function Dashboard({ lang }: { lang: Lang }) {
  const t = opsCopy[lang];
  const [step, dispatch] = useReducer(reduce, undefined, loadStep);
  // The next action appears under the same finger, so pause briefly after each
  // step: a double-click must not approve and then confirm a delivery.
  const [settling, setSettling] = useState(false);
  const action = actionFor[step];

  useEffect(() => {
    saveStep(step);
  }, [step]);

  useEffect(() => {
    if (!settling) return;
    const id = window.setTimeout(() => setSettling(false), 800);
    return () => window.clearTimeout(id);
  }, [settling]);

  const advance = (event: NonNullable<typeof action>) => {
    if (settling) return;
    setSettling(true);
    dispatch(event);
  };
  const lines = planLines(step);
  const shortage = driverBlanketShortage(step);
  const done = stepOrder.slice(1, stepOrder.indexOf(step) + 1) as Exclude<Step, 'draft'>[];
  const newLine = step === 'rerouted' ? 'hall-drivers' : step === 'closed' ? 'shop7-drivers' : '';

  return (
    <div className="ops" lang={lang}>
      <header className="ops-head">
        <p className="ops-tag"><Snowflake size={16} aria-hidden="true" />{t.tag}</p>
        <h1>{t.title}</h1>
        <p className="ops-cond">{t.conditions}</p>
        <a className="ops-link" href="#handover">{t.toHandover}</a>
      </header>

      <div className="ops-grid">
        <section className="ops-valley" aria-labelledby="ops-valley-h">
          <h2 id="ops-valley-h">{t.valleyTitle}</h2>
          <RouteMap step={step} t={t} />
          <ul className="ops-rows">
            {hubOrder.map((h) => {
              const s = hubState(h, step);
              if (s === 'hidden') return null;
              return (
                <li key={h} className="ops-hub">
                  <span className={`ops-mark ops-mark--${s}`} aria-hidden="true">{t.pinMark[h]}</span>
                  <span className="ops-hub__name"><strong>{t.hubs[h]}</strong> <span className="ops-muted">{t.hubPlace[h]}</span></span>
                  <span className={`ops-badge ops-badge--${s}`}>{t.hubState[s]}</span>
                  <span className="ops-hub__stock">{t.hubStock(h, s)}</span>
                </li>
              );
            })}
          </ul>
        </section>

        <section className="ops-needs" aria-labelledby="ops-needs-h">
          <h2 id="ops-needs-h">{t.needsTitle}</h2>
          <ul className="ops-rows">
            {groups.map((g) => (
              <li key={g.id} className="ops-need">
                <span><strong>{t.groups[g.id]}</strong> <span className="ops-muted">{t.groupPlace[g.id]}</span></span>
                <span className="ops-count">{t.people(g.people)}</span>
                <span className="ops-need__list">{t.needs(g.needs.map((i) => t.items[i]).join(', '))}</span>
              </li>
            ))}
          </ul>
        </section>

        <section className="ops-plan" aria-labelledby="ops-plan-h">
          <h2 id="ops-plan-h">{t.planTitle}</h2>
          {step !== 'draft' && (
            <div className={`ops-gap${shortage > 0 ? ' ops-gap--short' : ''}`}>
              {shortage > 0 ? <TriangleAlert size={20} aria-hidden="true" /> : <Check size={20} aria-hidden="true" />}
              <span>
                {t.shortage(shortage)}
                <small>{t.familyHeld(familyBlankets(step))}</small>
              </span>
            </div>
          )}
          <ol className="ops-rows">
            {lines.map((l) => (
              <li key={l.id} className={`ops-line ops-line--${l.status}${l.id === newLine ? ' ops-line--new' : ''}`}>
                <span className="ops-line__qty">{t.qty(l.qty, l.item)}</span>
                <span className="ops-line__route">
                  {t.hubs[l.from]}
                  <ArrowRight size={16} aria-hidden="true" />
                  <span className="ops-sr">{t.to}</span>
                  {t.groups[l.to]}, {t.groupPlace[l.to]}
                </span>
                <span className="ops-status">
                  {(l.status === 'delivered' || l.status === 'logged') && <Check size={16} aria-hidden="true" />}
                  {t.status[l.status]}
                </span>
              </li>
            ))}
          </ol>
          <p className="ops-note" aria-live="polite">{t.stepNote[step]}</p>
          <div className="ops-actions">
            {action && (
              <button type="button" className="ops-btn ops-btn--primary" aria-disabled={settling} onClick={() => advance(action)}>
                {t.actions[action]}
              </button>
            )}
            <button type="button" className="ops-btn ops-btn--quiet" onClick={() => dispatch('RESET')}>
              <RotateCcw size={18} aria-hidden="true" />
              {t.reset}
            </button>
          </div>
          {done.length > 0 && (
            <div className="ops-log">
              <h3>{t.logTitle}</h3>
              <ol>
                {done.map((s) => (
                  <li key={s}><time>{logTimes[s]}</time><span>{t.log[s]}</span></li>
                ))}
              </ol>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
