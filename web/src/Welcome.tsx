import WinterGuide from './brand/WinterGuide'
import { ArrowRight, Phone } from 'lucide-react'

export default function Welcome({ lang }: { lang: 'en' | 'hi' }) {
  const hi = lang === 'hi'
  return (
    <>
    <section className="welcome" aria-labelledby="emergency">
      <WinterGuide />
      <div className="welcome-paths">
        <h1 id="emergency">{hi ? 'क्या आपात स्थिति है?' : 'Is there an emergency?'}</h1>
        <p>{hi ? 'अगर किसी को तुरंत ख़तरा है, तो भारत की आपात सेवा को कॉल करें।' : 'If someone is in immediate danger, call India’s emergency services.'}</p>
        <a className="path-call" href="tel:112"><Phone size={21} aria-hidden="true" />{hi ? '112 पर कॉल करें' : 'Call 112'}</a>
        <div className="path-drill">
          <h2>{hi ? 'राहत अभ्यास' : 'Winter relief drill'}</h2>
          <p>{hi ? 'घटना की सूचना दें, मदद का वादा करें या समन्वयक के रूप में साइन इन करें।' : 'Report an incident, pledge supplies or sign in as a coordinator.'}</p>
          <a href="#home">{hi ? 'राहत में आगे बढ़ें' : 'Continue to Raahat'}<ArrowRight size={20} aria-hidden="true" /></a>
        </div>
      </div>
    </section>
    <p className="welcome-credit">
        {hi ? 'पृष्ठभूमि: ' : 'Background: '}
        <a href="https://commons.wikimedia.org/w/index.php?curid=182486659" target="_blank" rel="noreferrer">“Sonamarg, winter edition”</a>
        {hi ? ', हुमैरा अली, ' : ' by Humaira Ali, '}
        <a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noreferrer">CC BY-SA 4.0</a>
        {hi ? ', फीका किया गया' : ', cropped and faded'}
    </p>
    </>
  )
}
