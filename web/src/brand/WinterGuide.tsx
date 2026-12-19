import { useEffect, useRef } from 'react'
import './guide.css'

function Eye({ x }: { x: number }) {
  return <g transform={`translate(${x} 204)`}>
    <path className="brow" fill="#422e2b" d="M-24-16 Q-14-30 13-25 Q23-23 19-18 Q17-16 8-19 Q-10-21-24-16" />
    <g className="blink">
      <path fill="#fff2dd" d="M-20 2 Q-3-21 19 0 Q8 15-11 10Z" />
      <g className="pupil">
        <circle r="11.5" fill="#392821" />
        <circle cy="3" r="8" fill="#875032" />
        <circle cy="-1" r="7.4" fill="#241d24" />
        <circle cx="-4" cy="-4" r="3" fill="#fff" />
        <circle cx="4" cy="4" r="1.4" fill="#ffd09a" />
      </g>
      <path d="M-23 0 Q-5-22 20 0 Q1-15-17 4Z" fill="#3b2726" />
    </g>
  </g>
}

function Child() {
  return <svg viewBox="0 0 400 400" preserveAspectRatio="xMidYMax meet" className="child" aria-hidden="true">
    <defs>
      <pattern id="rib" width="8" height="20" patternUnits="userSpaceOnUse">
        <path d="M2 0V20" stroke="#923626" strokeWidth="2" opacity=".36" />
        <path d="M5 0V20" stroke="#ffda8e" strokeWidth="1.7" opacity=".5" />
      </pattern>
      <pattern id="stitch" width="32" height="26" patternUnits="userSpaceOnUse">
        <path fill="#ffe9bf" d="m16 1 4 8 7 4-7 4-4 8-4-8-7-4 7-4Z" />
        <path d="m16 9 3 4-3 4-3-4Z" fill="#d95426" />
        <circle cy="13" r="2.5" fill="#ffe9bf"/>
      </pattern>
    </defs>
    <g className="breath">
      <path fill="#143b46" d="M42 420Q43 340 108 314Q68 299 81 268Q90 248 154 242H253Q339 251 321 292L295 316Q363 337 367 420Z" />
      <path fill="#28616b" d="M47 412Q51 349 102 330L155 308L203 367L255 311Q345 330 353 410Z"/>
      <path fill="#3b7c80" d="M53 381Q64 341 118 328L147 343Q75 351 53 381M281 331Q325 334 343 373L312 351Z"/>
      <path fill="#102f42" d="M87 414L103 352L101 414M303 410L296 352L328 412M192 362H210V414H192Z"/>
      <path d="M201 370V406" stroke="#c4a477" strokeWidth="5" strokeDasharray="2 3" />
      <path fill="#1b4d58" d="M142 344Q39 286 100 259Q136 242 152 273L278 260Q372 269 279 333L243 348Z" />
      <path d="M113 264Q65 271 115 303M295 266Q333 269 298 300" fill="none" stroke="#579398" strokeWidth="6" strokeLinecap="round"/>
      <path fill="#a63523" d="M106 282Q113 242 200 257Q302 239 297 299L278 326H123Z"/>
      <g className="head-turn">
        <g className="nod">
          <path fill="#27232a" d="M108 221Q78 201 93 148Q93 65 206 62Q312 67 310 167L318 189L306 184Q316 204 291 234L298 246L269 240H123L99 247Z" />
          {[105,295].map(x => <g key={x}><ellipse cx={x} cy="219" rx="19" ry="24" fill="#d57b51"/><ellipse cx={x} cy="220" rx="10" ry="12" fill="#b96048"/></g>)}
          <path fill="#d88053" d="M109 197Q108 113 199 114Q291 112 291 196L287 235Q280 282 220 299Q200 305 176 298Q113 279 111 224Z" />
          <path fill="#efa568" d="M118 195Q137 124 201 134Q263 130 283 194L279 235Q266 279 209 293Q158 294 126 252Z" />
          <path fill="#ffb97b" d="M124 197Q125 169 180 162L232 149L274 192Q288 259 207 277Q124 272 124 197" />
          <g className="expression">
            <ellipse cx="143" cy="231" rx="21" ry="10" fill="#ec815c" />
            <ellipse cx="257" cy="231" rx="21" ry="10" fill="#ec815c" />
            {[137,147,156,244,253,263].map((x,i)=><circle key={x} cx={x} cy={228+i%3*3} r="1.7" fill="#ae513b"/>)}
            <Eye x={157} /><Eye x={243} />
            <path fill="#df7b50" d="M201 210L193 226Q200 234 207 226L203 225Z" />
            <path className="mouth" stroke="#723631" strokeWidth="3.5" fill="none" strokeLinecap="round" d="M181 252Q200 262 219 252" />
            <path d="M194 265Q201 268 207 265" stroke="#d77757" strokeWidth="2.5" fill="none"/>
          </g>
          <path fill="#2b2327" d="M103 188Q86 146 126 121L259 110Q320 113 293 215Q270 195 269 157Q266 170 276 182Q252 174 235 144Q217 169 177 174Q196 164 200 150Q185 169 138 173L152 160Q126 168 124 195L113 215Z"/>
          <path fill="none" stroke="#5b3c31" strokeWidth="5" strokeLinecap="round" d="M112 178Q118 144 154 137M155 158Q192 149 199 129M211 153Q225 142 228 128M254 137L278 156"/>
          <g className="pom">
            <circle cx="200" cy="47" r="30" fill="#d85a24" />
            {Array.from({length:14},(_,i)=><ellipse key={i} transform={`rotate(${i*360/14} 200 47)`} cx="200" cy="22" rx="8" ry="10" fill={i>5?'#ffad42':'#f78925'}/>)}
            <circle cx="196" cy="42" r="22" fill="#ff9c2f"/>
            <path d="M185 36L194 29M203 38L209 34M182 48L188 45" stroke="#ffcf70" strokeWidth="5" strokeLinecap="round"/>
          </g>
          <path fill="#cb4a21" d="M89 150Q86 55 195 47Q309 45 310 151Z"/>
          <path fill="#f88827" d="M94 137Q98 60 193 47Q278 51 295 136Z"/>
          <path fill="#ffa63d" d="M110 108Q128 47 208 49Q147 70 152 109Z"/>
          <path d="M101 115Q200 85 299 115L289 86Q200 60 110 86Z" fill="url(#stitch)" />
          <path fill="#bb411e" d="M83 166Q78 126 97 116Q193 87 300 116Q321 121 317 165Q202 120 83 166"/>
          <path fill="#ff922d" d="M83 158Q76 115 96 111Q206 83 303 112Q318 117 317 158Q201 116 83 158"/>
          <path fill="url(#rib)" d="M83 158Q76 115 96 111Q206 83 303 112Q318 117 317 158Q201 116 83 158"/>
          <path d="M94 112Q186 87 282 107" fill="none" stroke="#ffbf5e" strokeWidth="5" strokeLinecap="round"/>
        </g>
      </g>
      <path fill="#c64820" d="M118 268Q184 311 276 296L291 316Q277 356 174 363Q82 336 118 268"/>
      <path fill="#f08424" d="M117 267Q159 299 256 306L217 339Q95 319 117 267"/>
      <path d="M116 280Q136 308 230 320" stroke="#ffb141" strokeWidth="6" fill="none"/>
      <path fill="#ee7126" d="M180 336Q151 371 149 417H224L235 343Z"/>
      <path fill="url(#stitch)" d="M171 360H225V391H161Z" />
      <path fill="#d8531d" d="M282 267Q319 285 273 333Q256 353 169 366L146 326Q231 312 282 267"/>
      <path fill="#ff9129" d="M282 267Q313 284 264 317Q215 342 154 350L145 323Q229 308 282 267"/>
      <path fill="none" stroke="#ffbb54" strokeWidth="5" d="M152 330Q245 310 283 273" />
      <g className="mitten">
        <path d="M303 421L287 340L354 326L385 421Z" fill="#235665"/>
        <path d="M293 338Q259 325 258 304Q261 283 285 304L278 268Q271 224 314 221Q353 219 356 277L350 327Z" fill="#b64623"/>
        <path d="M299 331Q246 303 269 296L294 312L283 260Q282 226 312 226Q346 225 347 271L341 322Z" fill="#fe9128"/>
        <path d="M287 321L353 308L358 339L292 352Z" fill="#e66b25"/>
        <path d="M287 321L353 308L358 339L292 352Z" fill="url(#rib)"/>
        <path d="M298 259L333 280M305 286L326 251M297 274L334 265M317 288L312 252" stroke="#fff1d0" strokeWidth="5" strokeLinecap="round" />
      </g>
    </g>
  </svg>
}

export default function WinterGuide({ thanks = false }: { thanks?: boolean }) {
  const scene = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const root = scene.current!
    const motion = matchMedia('(prefers-reduced-motion: reduce)')
    function look(event: PointerEvent) {
      if (motion.matches) return
      const box = root.getBoundingClientRect()
      const dx = Math.max(-1, Math.min(1, (event.clientX - box.left) / box.width * 2 - 1))
      const dy = Math.max(-1, Math.min(1, (event.clientY - box.top) / box.height * 2 - 1))
      root.style.setProperty('--look-x', dx * 4 + 'px')
      root.style.setProperty('--look-y', dy * 2 + 'px')
      root.style.setProperty('--tilt', dx * 4 + 'deg')
    }
    function wave() {
      if (motion.matches) return
      root.querySelector('.mitten')?.animate([
        {transform:'translateY(180px)'}, {transform:'rotate(6deg)',offset:.28},
        {transform:'rotate(-10deg)'}, {transform:'rotate(9deg)'}, {transform:'rotate(-6deg)',offset:.78},
        {transform:'translateY(180px)'}
      ], {duration:1500,easing:'ease-in-out'})
    }
    window.addEventListener('pointermove', look)
    window.addEventListener('pointerdown', look)
    root.addEventListener('pointerdown', wave)
    if (thanks) wave()
    return () => {
      window.removeEventListener('pointermove', look)
      window.removeEventListener('pointerdown', look)
      root.removeEventListener('pointerdown', wave)
    }
  }, [thanks])
  return <div className="winter-portrait" ref={scene} aria-hidden="true">
    <Child />
    {Array.from({length:28},(_,i) => <i key={i} style={{
      left: (i * 37 % 100) + '%', width: 2 + i%5 + 'px',
      animationDuration: 5 + i%7 + 's', animationDelay: -(i * 1.73 % 11) + 's'
    }}/>)}
  </div>
}
