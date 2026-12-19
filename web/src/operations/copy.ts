import type { ForwardEvent, GroupId, HubId, HubState, Item, LineStatus, Step } from './planDemo';

export type Lang = 'en' | 'hi';

export interface OpsCopy {
  tag: string;
  title: string;
  conditions: string;
  toHandover: string;
  valleyTitle: string;
  mapTitle: string;
  mapDesc: string;
  places: { kangan: string; gund: string; sonamarg: string; zojila: string };
  roadOpen: string;
  roadClosed: string;
  hubs: Record<HubId, string>;
  hubPlace: Record<HubId, string>;
  pinMark: Record<HubId, string>;
  hubState: Record<HubState, string>;
  hubStock: (hub: HubId, state: HubState) => string;
  needsTitle: string;
  groups: Record<GroupId, string>;
  groupPlace: Record<GroupId, string>;
  people: (n: number) => string;
  needs: (list: string) => string;
  items: Record<Item, string>;
  qty: (n: number, item: Item) => string;
  to: string;
  planTitle: string;
  status: Record<LineStatus, string>;
  actions: Record<ForwardEvent, string>;
  reset: string;
  stepNote: Record<Step, string>;
  shortage: (n: number) => string;
  familyHeld: (n: number) => string;
  logTitle: string;
  log: Record<Exclude<Step, 'draft'>, string>;
  ho: {
    sim: string;
    title: string;
    route: string;
    expect: (n: number) => string;
    back: string;
    senderTitle: string;
    senderHint: string;
    codeAria: string;
    receiverTitle: string;
    codeLabel: string;
    codeHint: string;
    countLabel: string;
    of: (n: number) => string;
    less: string;
    more: string;
    confirm: string;
    again: string;
    mismatch: string;
    full: (n: number) => string;
    short: (qty: number, missing: number) => string;
  };
}

const en: OpsCopy = {
  tag: 'Simulation. Fictional places, no live data, no messages sent.',
  title: 'Coordinator board',
  conditions: 'Sonamarg is at −6°C after a night of heavy snow. The road past Sonamarg toward Zojila is shut.',
  toHandover: 'Open handover check',
  valleyTitle: 'Valley and hubs',
  mapTitle: 'Sindh valley route',
  mapDesc: 'Stylised map of NH1 from Kangan through Gund to Sonamarg. The road is closed beyond Sonamarg toward Zojila. Hub details are listed below the map.',
  places: { kangan: 'Kangan', gund: 'Gund', sonamarg: 'Sonamarg', zojila: 'Zojila' },
  roadOpen: 'NH1 open',
  roadClosed: 'Closed past Sonamarg',
  hubs: { shop3: 'Shop-3', hall: 'Community hall', shelter: 'Night shelter', kitchen: 'Community kitchen', shop7: 'Shop-7' },
  hubPlace: { shop3: 'Sonamarg', hall: 'Gund', shelter: 'Gund', kitchen: 'Kangan', shop7: 'Kangan' },
  pinMark: { shop3: '3', hall: 'H', shelter: 'S', kitchen: 'K', shop7: '7' },
  hubState: { ok: 'Stocked', stretched: 'Fully allocated', cancelled: 'Cancelled', found: 'New supplier', hidden: '' },
  hubStock: (hub, state) =>
    ({
      shop3: state === 'cancelled' ? 'Order cancelled. 0 blankets.' : '12 blankets held for drivers',
      hall: state === 'stretched' ? '12 blankets: 6 family, 6 drivers' : '12 blankets: 6 for the family, 6 spare',
      shelter: '6 places for the family',
      kitchen: '26 hot meals',
      shop7: '6 blankets ready',
    })[hub],
  needsTitle: 'Who needs what',
  groups: { drivers: 'Truck drivers', family: 'Family', tourists: 'Tourists' },
  groupPlace: { drivers: 'Sonamarg', family: 'Gund', tourists: 'Kangan' },
  people: (n) => `${n} people`,
  needs: (list) => `Needs ${list}`,
  items: { blankets: 'blankets', beds: 'shelter places', meals: 'meals' },
  qty: (n, item) => `${n} ${en.items[item]}`,
  to: 'to',
  planTitle: 'Relief plan',
  status: { proposed: 'Proposed', approved: 'Approved', delivered: 'Delivered', cancelled: 'Cancelled', logged: 'Logged' },
  actions: {
    APPROVE: 'Approve plan',
    DELIVER_FAMILY_MEALS: 'Confirm 6 family meals delivered',
    CANCEL_SHOP3: 'Simulate Shop-3 cancelling',
    ACCEPT_REROUTE: 'Move 6 spare hall blankets to drivers',
    FIND_SHOP7: 'Find another supplier',
    LOG_SHOP7: 'Log 6 blankets from Shop-7',
  },
  reset: 'Reset demo',
  stepNote: {
    draft: 'Check the lines below, then approve the plan.',
    approved: 'Plan approved. The Kangan kitchen is cooking 26 meals.',
    mealsDelivered: 'The Gund family has its 6 meals.',
    cancelled: "Shop-3 cancelled its 12 blankets. The hall has 6 spare after the family's 6. Moving those to the drivers leaves the family's share alone.",
    rerouted: 'Drivers have 6 of 12 blankets, so they are still 6 short. The family keeps its 6.',
    sourcing: 'Shop-7 in Kangan has 6 blankets ready. Log them to close the gap.',
    closed: 'All 12 drivers have blankets. Plan closed.',
  },
  shortage: (n) => (n === 0 ? 'Sonamarg drivers: no blanket shortage' : `Sonamarg drivers are short ${n} blankets`),
  familyHeld: (n) => `Gund family keeps its ${n} blankets`,
  logTitle: 'Log',
  log: {
    approved: 'Plan approved: 26 meals, 18 blankets, 6 shelter places.',
    mealsDelivered: '6 meals delivered to the Gund family.',
    cancelled: 'Shop-3 cancelled 12 blankets for Sonamarg.',
    rerouted: '6 spare hall blankets moved to the drivers.',
    sourcing: 'Shop-7 in Kangan has 6 blankets.',
    closed: '6 blankets from Shop-7 logged. Gap closed.',
  },
  ho: {
    sim: 'Simulation. The code is shown here so you can try it.',
    title: 'Handover check',
    route: 'Shop-7 to truck drivers, Sonamarg',
    expect: (n) => `${n} blankets on this load`,
    back: 'Back to coordinator board',
    senderTitle: "Sender's screen",
    senderHint: 'Shop-7 shows this code. Read it out at the truck.',
    codeAria: 'Handover code',
    receiverTitle: 'Receiver',
    codeLabel: 'Code from sender',
    codeHint: '4 digits',
    countLabel: 'Blankets counted',
    of: (n) => `of ${n} sent`,
    less: 'One less',
    more: 'One more',
    confirm: 'Confirm handover',
    again: 'Start again',
    mismatch: "Code doesn't match. Check the 4 digits on the sender's screen.",
    full: (n) => `${n} blankets received. Handover logged for the drivers.`,
    short: (q, m) => `${q} of 6 received. ${m} short, flagged for the coordinator.`,
  },
};

const hi: OpsCopy = {
  tag: 'अभ्यास। काल्पनिक जगहें, कोई लाइव डेटा नहीं, कोई संदेश नहीं भेजा जाता।',
  title: 'समन्वयक बोर्ड',
  conditions: 'रात भर की भारी बर्फ़ के बाद सोनमर्ग में −6°C है। सोनमर्ग से आगे ज़ोजिला की ओर सड़क बंद है।',
  toHandover: 'हैंडओवर जाँच खोलें',
  valleyTitle: 'घाटी और हब',
  mapTitle: 'सिंध घाटी का रास्ता',
  mapDesc: 'कंगन से गुंड होते हुए सोनमर्ग तक NH1 का सरल नक्शा। सोनमर्ग से आगे ज़ोजिला की ओर सड़क बंद है। हब की जानकारी नक्शे के नीचे सूची में है।',
  places: { kangan: 'कंगन', gund: 'गुंड', sonamarg: 'सोनमर्ग', zojila: 'ज़ोजिला' },
  roadOpen: 'NH1 खुला',
  roadClosed: 'सोनमर्ग के आगे बंद',
  hubs: { shop3: 'दुकान-3', hall: 'सामुदायिक हॉल', shelter: 'रैन बसेरा', kitchen: 'सामुदायिक रसोई', shop7: 'दुकान-7' },
  hubPlace: { shop3: 'सोनमर्ग', hall: 'गुंड', shelter: 'गुंड', kitchen: 'कंगन', shop7: 'कंगन' },
  pinMark: { shop3: '3', hall: 'हॉ', shelter: 'ब', kitchen: 'र', shop7: '7' },
  hubState: { ok: 'स्टॉक में', stretched: 'पूरा बँटा', cancelled: 'रद्द', found: 'नया सप्लायर', hidden: '' },
  hubStock: (hub, state) =>
    ({
      shop3: state === 'cancelled' ? 'ऑर्डर रद्द। 0 कंबल।' : 'ड्राइवरों के लिए 12 कंबल',
      hall: state === 'stretched' ? '12 कंबल: 6 परिवार, 6 ड्राइवर' : '12 कंबल: 6 परिवार के लिए, 6 अतिरिक्त',
      shelter: 'परिवार के लिए 6 जगह',
      kitchen: '26 गरम भोजन',
      shop7: '6 कंबल तैयार',
    })[hub],
  needsTitle: 'किसे क्या चाहिए',
  groups: { drivers: 'ट्रक ड्राइवर', family: 'परिवार', tourists: 'पर्यटक' },
  groupPlace: { drivers: 'सोनमर्ग', family: 'गुंड', tourists: 'कंगन' },
  people: (n) => `${n} लोग`,
  needs: (list) => `ज़रूरत: ${list}`,
  items: { blankets: 'कंबल', beds: 'आश्रय स्थान', meals: 'भोजन' },
  qty: (n, item) => `${n} ${hi.items[item]}`,
  to: 'को',
  planTitle: 'राहत योजना',
  status: { proposed: 'प्रस्तावित', approved: 'स्वीकृत', delivered: 'पहुँचा', cancelled: 'रद्द', logged: 'दर्ज' },
  actions: {
    APPROVE: 'योजना स्वीकृत करें',
    DELIVER_FAMILY_MEALS: 'परिवार के 6 भोजन पहुँचने की पुष्टि करें',
    CANCEL_SHOP3: 'दुकान-3 का ऑर्डर रद्द होना दिखाएँ',
    ACCEPT_REROUTE: 'हॉल के 6 अतिरिक्त कंबल ड्राइवरों को दें',
    FIND_SHOP7: 'दूसरा सप्लायर खोजें',
    LOG_SHOP7: 'दुकान-7 से 6 कंबल दर्ज करें',
  },
  reset: 'डेमो फिर से शुरू करें',
  stepNote: {
    draft: 'नीचे की पंक्तियाँ जाँचें, फिर योजना स्वीकृत करें।',
    approved: 'योजना स्वीकृत। कंगन की रसोई 26 भोजन बना रही है।',
    mealsDelivered: 'गुंड परिवार को उसके 6 भोजन मिल गए।',
    cancelled: 'दुकान-3 ने 12 कंबल रद्द कर दिए। परिवार के 6 के बाद हॉल में 6 कंबल बचे हैं। इन्हें ड्राइवरों को देने से परिवार का हिस्सा नहीं घटता।',
    rerouted: 'ड्राइवरों के पास 12 में से 6 कंबल हैं, यानी अब भी 6 कम। परिवार के 6 कंबल वहीं हैं।',
    sourcing: 'कंगन की दुकान-7 के पास 6 कंबल तैयार हैं। कमी पूरी करने के लिए इन्हें दर्ज करें।',
    closed: 'सभी 12 ड्राइवरों को कंबल मिल गए। योजना पूरी।',
  },
  shortage: (n) => (n === 0 ? 'सोनमर्ग ड्राइवर: कंबल की कोई कमी नहीं' : `सोनमर्ग ड्राइवरों के लिए ${n} कंबल कम`),
  familyHeld: (n) => `गुंड परिवार के ${n} कंबल सुरक्षित`,
  logTitle: 'घटनाक्रम',
  log: {
    approved: 'योजना स्वीकृत: 26 भोजन, 18 कंबल, आश्रय में 6 जगह।',
    mealsDelivered: 'गुंड परिवार को 6 भोजन पहुँचे।',
    cancelled: 'दुकान-3 ने सोनमर्ग के 12 कंबल रद्द किए।',
    rerouted: 'हॉल के 6 अतिरिक्त कंबल ड्राइवरों को दिए।',
    sourcing: 'कंगन की दुकान-7 के पास 6 कंबल मिले।',
    closed: 'दुकान-7 के 6 कंबल दर्ज। कमी पूरी।',
  },
  ho: {
    sim: 'अभ्यास। कोड यहीं दिखाया गया है ताकि आप आज़मा सकें।',
    title: 'हैंडओवर जाँच',
    route: 'दुकान-7 से ट्रक ड्राइवर, सोनमर्ग',
    expect: (n) => `इस खेप में ${n} कंबल`,
    back: 'समन्वयक बोर्ड पर लौटें',
    senderTitle: 'भेजने वाले की स्क्रीन',
    senderHint: 'दुकान-7 यह कोड दिखाती है। ट्रक पर इसे पढ़कर सुनाएँ।',
    codeAria: 'हैंडओवर कोड',
    receiverTitle: 'लेने वाला',
    codeLabel: 'भेजने वाले का कोड',
    codeHint: '4 अंक',
    countLabel: 'गिने गए कंबल',
    of: (n) => `भेजे गए ${n} में से`,
    less: 'एक कम',
    more: 'एक ज़्यादा',
    confirm: 'हैंडओवर पक्का करें',
    again: 'फिर से शुरू करें',
    mismatch: 'कोड मेल नहीं खाता। भेजने वाले की स्क्रीन पर 4 अंक फिर देखें।',
    full: (n) => `${n} कंबल मिले। ड्राइवरों के लिए हैंडओवर दर्ज हुआ।`,
    short: (q, m) => `6 में से ${q} मिले। ${m} कम, समन्वयक के लिए चिह्नित।`,
  },
};

export const opsCopy: Record<Lang, OpsCopy> = { en, hi };
