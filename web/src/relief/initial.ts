import type { Group, Offer } from './engine'
import type { Call, Lang } from './data'
type Text = Record<Lang, string>

export const GROUP_LABELS: Record<string, Text> = {
  'snm-drivers': { en: '12 drivers in vehicles, taxi stand', hi: 'टैक्सी स्टैंड पर गाड़ियों में 12 ड्राइवर' },
  'snm-family': { en: 'Family of 6 in an unheated room', hi: 'बिना हीटिंग वाले कमरे में 6 लोगों का परिवार' },
  'snm-pilgrims': { en: '8 travellers sheltering in the mosque hall', hi: 'मस्जिद के हॉल में रुके 8 यात्री' },
  'gund-homes': { en: '20 people in homes without power', hi: 'बिना बिजली वाले घरों में 20 लोग' },
  'kgn-house': { en: '5 people whose roof collapsed', hi: 'छत गिरने से बेघर 5 लोग' },
}

export const GROUPS: Group[] = [
  { id: 'snm-drivers', incidentId: 'sonamarg-avalanche', people: 12, place: 'Sonamarg', exposure: 'outdoors', vulnerable: 0, needs: { blankets: 12, meals: 12 } },
  { id: 'snm-family', incidentId: 'sonamarg-avalanche', people: 6, place: 'Sonamarg', exposure: 'unheated', vulnerable: 2, needs: { blankets: 6, shelter: 6 } },
  { id: 'snm-pilgrims', incidentId: 'sonamarg-avalanche', people: 8, place: 'Sonamarg', exposure: 'heated', vulnerable: 1, needs: { meals: 8 } },
  { id: 'gund-homes', incidentId: 'gund-power', people: 20, place: 'Gund', exposure: 'unheated', vulnerable: 4, needs: { blankets: 10, meals: 20 } },
  { id: 'kgn-house', incidentId: 'kangan-roof', people: 5, place: 'Kangan', exposure: 'unheated', vulnerable: 1, needs: { shelter: 5, blankets: 5 } },
]

export const CALLS: Call[] = [
  { incidentId: 'sonamarg-avalanche', at: '04:40', people: 12, language: { en: 'Kashmiri', hi: 'कश्मीरी' }, summary: { en: 'Truck driver: about a dozen vehicles stopped at the taxi stand, engines off to save fuel, no blankets.', hi: 'ट्रक ड्राइवर: टैक्सी स्टैंड पर करीब दर्जन गाड़ियाँ रुकी हैं, ईंधन बचाने को इंजन बंद, कंबल नहीं।' } },
  { incidentId: 'sonamarg-avalanche', at: '05:15', people: 6, language: { en: 'Hindi', hi: 'हिंदी' }, summary: { en: 'Mother of four: heater failed, two small children, room is very cold.', hi: 'चार बच्चों की माँ: हीटर ख़राब, दो छोटे बच्चे, कमरा बहुत ठंडा।' } },
  { incidentId: 'sonamarg-avalanche', at: '06:02', people: 12, language: { en: 'Urdu', hi: 'उर्दू' }, summary: { en: 'Second driver confirms the same group; nobody has eaten since last evening.', hi: 'दूसरे ड्राइवर ने उसी समूह की पुष्टि की; कल शाम से किसी ने खाना नहीं खाया।' } },
  { incidentId: 'sonamarg-avalanche', at: '07:30', people: 8, language: { en: 'English', hi: 'अंग्रेज़ी' }, summary: { en: 'Travellers in the mosque hall are warm but need food for 8.', hi: 'मस्जिद के हॉल में यात्री गर्म हैं, पर 8 लोगों के लिए खाना चाहिए।' } },
  { incidentId: 'gund-power', at: '21:10', people: 20, language: { en: 'Kashmiri', hi: 'कश्मीरी' }, summary: { en: 'Sarpanch: about twenty homes without power, elderly residents, blankets running short.', hi: 'सरपंच: करीब बीस घरों में बिजली नहीं, बुज़ुर्ग हैं, कंबल कम पड़ रहे हैं।' } },
  { incidentId: 'gund-power', at: '07:05', people: 20, language: { en: 'Hindi', hi: 'हिंदी' }, summary: { en: 'Resident: wood is wet, hard to cook; hot meals would help.', hi: 'निवासी: लकड़ी गीली है, खाना बनाना मुश्किल; गर्म खाना मदद करेगा।' } },
  { incidentId: 'kangan-roof', at: '02:20', people: 5, language: { en: 'Kashmiri', hi: 'कश्मीरी' }, summary: { en: 'Neighbour: roof fell in, family of five out, staying with us tonight only.', hi: 'पड़ोसी: छत गिर गई, पाँच लोगों का परिवार बाहर, आज रात ही हमारे पास।' } },
]

export const SEED_OFFERS: Offer[] = [
  { id: 'shop-3', incidentId: 'sonamarg-avalanche', from: 'Shop-3 (Sonamarg market)', place: 'Sonamarg', resource: 'blankets', qty: 12, status: 'active', source: 'seed' },
  { id: 'hall-gund', incidentId: 'sonamarg-avalanche', from: 'Gund community hall store', place: 'Gund', resource: 'blankets', qty: 12, status: 'active', source: 'seed' },
  { id: 'dhaba-1', incidentId: 'sonamarg-avalanche', from: 'Dhaba-1 (highway)', place: 'Sonamarg', resource: 'meals', qty: 20, status: 'active', source: 'seed' },
  { id: 'hotel-2', incidentId: 'sonamarg-avalanche', from: 'Hotel-2 (heated rooms)', place: 'Sonamarg', resource: 'shelter', qty: 6, status: 'active', source: 'seed' },
  { id: 'gund-kitchen', incidentId: 'gund-power', from: 'Gund mosque kitchen', place: 'Gund', resource: 'meals', qty: 10, status: 'active', source: 'seed' },
]

