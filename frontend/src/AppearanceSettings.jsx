import { useState } from 'react'
import { Check, Moon, Sun, RotateCcw, Palette } from 'lucide-react'
import './datamind-theme.css'

const key = 'datamind.appearance.v2'
const colours = [
  ['Violet', '#7C3AED'], ['Ocean', '#2563EB'], ['Teal', '#0D9488'],
  ['Forest', '#15803D'], ['Rose', '#E11D48'], ['Amber', '#F59E0B']
]
const defaults = { mode: 'dark', accent: colours[0][1] }
const valid = value => typeof value === 'string' && /^#[a-f0-9]{6}$/i.test(value)

function read() {
  try {
    const saved = JSON.parse(window.localStorage.getItem(key))
    if (['light', 'dark'].includes(saved?.mode) && valid(saved.accent)) {
      return { mode: saved.mode, accent: saved.accent.toUpperCase() }
    }
  } catch { /* Private browsing may disallow storage. */ }
  return defaults
}

function brightness(hex) {
  const rgb = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255)
    .map(n => n <= 0.04045 ? n / 12.92 : ((n + 0.055) / 1.055) ** 2.4)
  return rgb[0] * 0.2126 + rgb[1] * 0.7152 + rgb[2] * 0.0722
}

function ink(hex) {
  return brightness(hex) > 0.179 ? '#000000' : '#FFFFFF'
}

// Preserve the selected fill. Adjust its shade for text on neutral surfaces.
function readable(hex, dark) {
  const rgb = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16))
  for (let i = 0; i <= 20; i++) {
    const shade = '#' + rgb.map(n => Math.round(n + ((dark ? 255 : 0) - n) * i / 20)
      .toString(16).padStart(2, '0')).join('')
    if (dark ? brightness(shade) >= 0.41 : brightness(shade) <= 0.105) return shade
  }
  return dark ? '#FFFFFF' : '#000000'
}

let current = read()
function apply(pref) {
  current = pref
  if (typeof document === 'undefined') return
  const root = document.documentElement
  root.dataset.dmMode = pref.mode
  root.style.setProperty('--dm-accent', pref.accent)
  root.style.setProperty('--dm-on', ink(pref.accent))
  root.style.setProperty('--dm-link', readable(pref.accent, pref.mode === 'dark'))
}
apply(current)

function Mode({ mode, selected, onPick }) {
  const Icon = mode === 'light' ? Sun : Moon
  return (
    <button type="button" className="dm-mode" aria-pressed={selected} onClick={onPick}>
      <span aria-hidden="true" className={'dm-mini dm-mini-' + mode}>
        <span className="dm-rail"><i /><i /><i /></span>
        <span className="dm-chart"><i /><i /><i /><i /><i /><i /><i /></span>
      </span>
      <span className="dm-label"><Icon size={16} />{mode === 'light' ? 'Light' : 'Dark'}
        {selected && <Check size={17} aria-hidden="true" />}
      </span>
    </button>
  )
}

export default function AppearanceSettings() {
  const [pref, setPref] = useState(() => current)
  const [draft, setDraft] = useState(pref.accent)
  const [status, setStatus] = useState('Changes save automatically in this browser.')
  const name = colours.find(([, hex]) => hex === pref.accent)?.[0] || 'Custom'
  function change(next, reset = false) {
    apply(next)
    setPref(next)
    setDraft(next.accent)
    try {
      window.localStorage.setItem(key, JSON.stringify(next))
      setStatus(reset ? 'Default colours restored.' : 'Saved in this browser.')
    } catch {
      setStatus('Applied for this session. Allow browser storage to keep changes after a refresh.')
    }
  }
  function setAccent(accent) {
    change({ ...pref, accent: accent.toUpperCase() })
  }
  return (
    <section className="dm-prefs" aria-labelledby="dm-title">
      <div className="dm-head">
        <div><h2 id="dm-title"><Palette size={23} />Appearance</h2>
          <p>Choose how your workspace looks.</p></div>
        <button type="button" className="dm-reset" onClick={() => change(defaults, true)}>
          <RotateCcw size={15} /> Restore defaults
        </button>
      </div>
      <div className="dm-section">
        <div><h3>Display mode</h3><p>Choose a light or dark background.</p></div>
        <div className="dm-modes" role="group" aria-label="Display mode">
          {['light', 'dark'].map(mode => <Mode key={mode} mode={mode} selected={mode === pref.mode}
            onPick={() => change({ ...pref, mode })} />)}
        </div>
      </div>
      <div className="dm-section">
        <div><h3>Accent colour</h3><p>Used for buttons, links and selected items.</p></div>
        <div>
          <div className="dm-swatches" role="group" aria-label="Accent colour">
            {colours.map(([label, hex]) => (
              <button type="button" key={hex} title={label} aria-label={label} aria-pressed={pref.accent === hex}
                onClick={() => setAccent(hex)} style={{ backgroundColor: hex, color: ink(hex) }}>
                {pref.accent === hex && <Check size={18} strokeWidth={3} aria-hidden="true" />}
              </button>
            ))}
          </div>
          <p className="dm-colour-name">{name} · {pref.accent}</p>
          <label className="dm-custom" htmlFor="dm-hex">Custom colour</label>
          <div className="dm-inputs">
            <input aria-label="Pick a custom colour" type="color" value={pref.accent}
              onChange={e => setAccent(e.target.value)} />
            <input id="dm-hex" type="text" spellCheck={false} value={draft} aria-invalid={!valid(draft)}
              aria-describedby="dm-hint" onChange={e => {
                const value = e.target.value.trim()
                setDraft(value)
                if (valid(value)) setAccent(value)
              }} onKeyDown={e => { if (e.key === 'Escape') setDraft(pref.accent) }} />
          </div>
          <p id="dm-hint">{valid(draft) ? 'Text shades adjust for readability.' : 'Enter a six-digit colour such as #2563EB. The previous colour is still active.'}</p>
        </div>
      </div>
      <p role="status" className="dm-status">{status}</p>
    </section>
  )
}
