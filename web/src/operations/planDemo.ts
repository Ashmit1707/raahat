// Scripted simulation for the coordinator demo. No matching engine:
// every step and number is fixed so the story plays the same each time.

export type Step =
  | 'draft'
  | 'approved'
  | 'mealsDelivered'
  | 'cancelled'
  | 'rerouted'
  | 'sourcing'
  | 'closed';

export type ForwardEvent =
  | 'APPROVE'
  | 'DELIVER_FAMILY_MEALS'
  | 'CANCEL_SHOP3'
  | 'ACCEPT_REROUTE'
  | 'FIND_SHOP7'
  | 'LOG_SHOP7';

export type PlanEvent = ForwardEvent | 'RESET';

export const stepOrder: Step[] = [
  'draft',
  'approved',
  'mealsDelivered',
  'cancelled',
  'rerouted',
  'sourcing',
  'closed',
];

/** The one forward action offered at each step. */
export const actionFor: Record<Step, ForwardEvent | null> = {
  draft: 'APPROVE',
  approved: 'DELIVER_FAMILY_MEALS',
  mealsDelivered: 'CANCEL_SHOP3',
  cancelled: 'ACCEPT_REROUTE',
  rerouted: 'FIND_SHOP7',
  sourcing: 'LOG_SHOP7',
  closed: null,
};

/** Events that don't belong to the current step leave it unchanged. */
export function reduce(step: Step, event: PlanEvent): Step {
  if (event === 'RESET') return 'draft';
  if (actionFor[step] !== event) return step;
  return stepOrder[stepOrder.indexOf(step) + 1] ?? step;
}

export type GroupId = 'drivers' | 'family' | 'tourists';
export type HubId = 'shop3' | 'hall' | 'shelter' | 'kitchen' | 'shop7';
export type Item = 'blankets' | 'beds' | 'meals';
export type LineStatus = 'proposed' | 'approved' | 'delivered' | 'cancelled' | 'logged';

export interface Group {
  id: GroupId;
  people: number;
  needs: Item[];
}

export const groups: Group[] = [
  { id: 'drivers', people: 12, needs: ['blankets', 'meals'] },
  { id: 'family', people: 6, needs: ['blankets', 'beds', 'meals'] },
  { id: 'tourists', people: 8, needs: ['meals'] },
];

export interface Line {
  id: string;
  from: HubId;
  to: GroupId;
  item: Item;
  qty: number;
  status: LineStatus;
}

const reached = (step: Step, s: Step) => stepOrder.indexOf(step) >= stepOrder.indexOf(s);

export function planLines(step: Step): Line[] {
  const base: LineStatus = step === 'draft' ? 'proposed' : 'approved';
  const lines: Line[] = [
    { id: 'shop3-drivers', from: 'shop3', to: 'drivers', item: 'blankets', qty: 12, status: reached(step, 'cancelled') ? 'cancelled' : base },
    { id: 'hall-family', from: 'hall', to: 'family', item: 'blankets', qty: 6, status: base },
    { id: 'shelter-family', from: 'shelter', to: 'family', item: 'beds', qty: 6, status: base },
    { id: 'kitchen-drivers', from: 'kitchen', to: 'drivers', item: 'meals', qty: 12, status: base },
    { id: 'kitchen-family', from: 'kitchen', to: 'family', item: 'meals', qty: 6, status: reached(step, 'mealsDelivered') ? 'delivered' : base },
    { id: 'kitchen-tourists', from: 'kitchen', to: 'tourists', item: 'meals', qty: 8, status: base },
  ];
  if (reached(step, 'rerouted')) {
    lines.push({ id: 'hall-drivers', from: 'hall', to: 'drivers', item: 'blankets', qty: 6, status: 'approved' });
  }
  if (reached(step, 'closed')) {
    lines.push({ id: 'shop7-drivers', from: 'shop7', to: 'drivers', item: 'blankets', qty: 6, status: 'logged' });
  }
  return lines;
}

function blanketsFor(step: Step, group: GroupId): number {
  return planLines(step)
    .filter((l) => l.to === group && l.item === 'blankets' && l.status !== 'cancelled')
    .reduce((sum, l) => sum + l.qty, 0);
}

/** Blankets still missing for the 12 Sonamarg drivers: 0, then 12, 6, 0. */
export function driverBlanketShortage(step: Step): number {
  return Math.max(0, 12 - blanketsFor(step, 'drivers'));
}

/**
 * What the public "Needed" list shows at each step: only the uncovered
 * shortage, by hub, resource and quantity. Covered needs are not listed,
 * so nobody brings supplies that are already arranged.
 */
export function publicNeeds(step: Step): { id: 'blankets'; qty: number }[] {
  const qty = driverBlanketShortage(step);
  return qty > 0 ? [{ id: 'blankets', qty }] : [];
}

// The drill step is kept on this device so the home page and the coordinator
// board tell the same story, and leaving the board does not restart the drill.
export const STEP_KEY = 'raahat.drill.step';

export function loadStep(): Step {
  try {
    const value = localStorage.getItem(STEP_KEY);
    return value && (stepOrder as string[]).includes(value) ? (value as Step) : 'draft';
  } catch {
    return 'draft';
  }
}

export function saveStep(step: Step): void {
  try {
    localStorage.setItem(STEP_KEY, step);
  } catch {
    /* private mode: the drill still runs, it just restarts on reload */
  }
}

/** Blankets promised to the Gund family. Stays 6 at every step. */
export function familyBlankets(step: Step): number {
  return blanketsFor(step, 'family');
}

export type HubState = 'ok' | 'stretched' | 'cancelled' | 'found' | 'hidden';

export function hubState(hub: HubId, step: Step): HubState {
  if (hub === 'shop3') return reached(step, 'cancelled') ? 'cancelled' : 'ok';
  if (hub === 'hall') return reached(step, 'rerouted') ? 'stretched' : 'ok';
  if (hub === 'shop7') return reached(step, 'sourcing') ? 'found' : 'hidden';
  return 'ok';
}

// Handover check. The code is fictional and shown on screen for the demo.
export const HANDOVER_CODE = '4729';
export const HANDOVER_EXPECTED = 6;

export type HandoverResult =
  | { kind: 'mismatch' }
  | { kind: 'full'; qty: number }
  | { kind: 'short'; qty: number; missing: number };

export function checkHandover(code: string, qty: number): HandoverResult {
  if (code.trim() !== HANDOVER_CODE) return { kind: 'mismatch' };
  if (qty >= HANDOVER_EXPECTED) return { kind: 'full', qty: HANDOVER_EXPECTED };
  return { kind: 'short', qty, missing: HANDOVER_EXPECTED - qty };
}
