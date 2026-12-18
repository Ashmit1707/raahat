// Fictional incoming reports for the drill, not yet part of any incident. Places are real; people and calls are not.
// Times are relative to now so the drill always looks current.
import type { Report } from './reports'

const at = (hoursAgo: number) => new Date(Date.now() - hoursAgo * 3600_000).toISOString()

export const SEED_REPORTS: Report[] = [
  { id: 'r1', at: at(2.5), lat: 34.290, lon: 75.150, village: 'Kullan', kind: 'power', subject: 'kullan-mohalla', people: 15, exposure: 'unheated', vulnerable: 3,
    needs: { blankets: 8 }, language: { en: 'Kashmiri', hi: 'कश्मीरी' },
    summary: { en: 'No power in the lower mohalla since 6 am. About 15 people, elderly among them. Need blankets.', hi: 'सुबह 6 बजे से निचले मोहल्ले में बिजली नहीं। करीब 15 लोग, बुज़ुर्ग भी। कंबल चाहिए।' } },
  { id: 'r2', at: at(2), lat: 34.292, lon: 75.155, village: 'Kullan', kind: 'power', subject: 'kullan-mohalla', people: 14, exposure: 'unheated', vulnerable: 3,
    needs: { blankets: 8, meals: 15 }, language: { en: 'Hindi', hi: 'हिंदी' },
    summary: { en: 'Same mohalla, a second caller: no way to cook, would like hot meals for everyone.', hi: 'उसी मोहल्ले से दूसरा कॉलर: खाना बनाने का साधन नहीं, सबके लिए गर्म खाना चाहिए।' } },
  { id: 'r3', at: at(1.5), lat: 34.285, lon: 75.160, village: 'Kullan', kind: 'power', subject: 'kullan-hostel', people: 30, exposure: 'unheated', vulnerable: 0,
    needs: { blankets: 30, meals: 30 }, language: { en: 'Urdu', hi: 'उर्दू' },
    summary: { en: 'School hostel warden: generator failing, 30 students, blankets and food for tonight.', hi: 'स्कूल हॉस्टल वार्डन: जनरेटर बंद हो रहा है, 30 छात्र, आज रात के लिए कंबल और खाना।' } },
  { id: 'r4', at: at(1), lat: 34.180, lon: 74.820, village: 'Wayil', kind: 'road', subject: 'wayil-truck', people: 2, exposure: 'outdoors', vulnerable: 0,
    needs: { blankets: 2, meals: 2 }, language: { en: 'English', hi: 'अंग्रेज़ी' },
    summary: { en: 'Truck stuck on the Wayil bridge approach. Driver and helper in the cab, engine off.', hi: 'वायिल पुल के पास ट्रक फँसा। ड्राइवर और हेल्पर केबिन में, इंजन बंद।' } },
  { id: 'r5', at: at(0.5), lat: 34.250, lon: 75.410, village: 'Baltal', kind: 'avalanche', subject: 'baltal-buried', people: 2, exposure: 'outdoors', vulnerable: 0,
    needs: {}, lifeThreat: true, language: { en: 'Kashmiri', hi: 'कश्मीरी' },
    summary: { en: 'Two people buried under snow near Baltal. Passed to 112 and the rescue team.', hi: 'बालटाल के पास दो लोग बर्फ़ में दबे। 112 और बचाव दल को भेजा गया।' } },
]
