// Opens the installed app on a connected emulator and checks, inside the real
// WebView, what only exists on Android: the Python server, the locked logins,
// Downloads, the session cookie and a restart. Needs adb and a debug build.
// Usage: node smoke.mjs <folder for screenshots>
import { execFileSync } from 'node:child_process'
import { mkdirSync, writeFileSync } from 'node:fs'

const APP = 'net.pu2bru.qsomanager'
const PORT = 18473
const out = process.argv[2] || 'smoke'
mkdirSync(out, { recursive: true })
const adb = (...args) =>
  execFileSync('adb', args, { maxBuffer: 1 << 28, timeout: 60000, stdio: ['ignore', 'pipe', 'pipe'] })
const sleep = (ms) => new Promise((done) => setTimeout(done, ms))
const check = (ok, what) => {
  if (!ok) throw new Error('FAILED: ' + what)
  console.log('ok   ' + what)
}

async function until(what, seconds, probe) {
  const end = Date.now() + seconds * 1000
  let last
  while (Date.now() < end) {
    try {
      const value = await probe()
      if (value) return value
    } catch (error) {
      last = error
    }
    await sleep(1000)
  }
  throw new Error(`Timed out: ${what}. ${last?.message || ''}`)
}

async function open() {
  const began = Date.now()
  adb('shell', 'am', 'start', '-W', '-n', `${APP}/.MainActivity`)
  const target = await until('the interface', 240, async () => {
    const pid = adb('shell', 'pidof', APP).toString().trim()
    adb('forward', 'tcp:9222', `localabstract:webview_devtools_remote_${pid}`)
    const pages = await (await fetch('http://127.0.0.1:9222/json')).json()
    return pages.find((p) => p.url.startsWith(`http://127.0.0.1:${PORT}/`))
  })
  const socket = new WebSocket(target.webSocketDebuggerUrl)
  await new Promise((done, fail) => {
    socket.onopen = done
    socket.onerror = () => fail(new Error('No connection to the WebView'))
  })
  const waiting = new Map()
  let id = 0
  socket.onmessage = ({ data }) => {
    const message = JSON.parse(data)
    waiting.get(message.id)?.(message)
    waiting.delete(message.id)
  }
  const send = (method, params) => new Promise((done, fail) => {
    const timer = setTimeout(
      () => fail(new Error('The page did not answer: ' + JSON.stringify(params).slice(0, 200))), 60000)
    waiting.set(++id, (message) => {
      clearTimeout(timer)
      done(message)
    })
    socket.send(JSON.stringify({ id, method, params }))
  })
  const run = async (expression) => {
    const answer = await send('Runtime.evaluate', {
      expression: `(async()=>{${expression}})()`, awaitPromise: true, returnByValue: true,
    })
    const problem = answer.error || answer.result?.exceptionDetails
    if (problem) throw new Error(JSON.stringify(problem).slice(0, 600))
    return answer.result.result.value
  }
  await until('the page', 60, () => run(`return !!document.querySelector('.u-bottom')`))
  console.log(`opened in ${((Date.now() - began) / 1000).toFixed(1)} s`)
  const call = (method, path, body) =>
    run(`const r=await fetch(${JSON.stringify(path)},{method:${JSON.stringify(method)},
      headers:{'Content-Type':'application/json'},body:${body === undefined ? 'undefined' : JSON.stringify(JSON.stringify(body))}});
      return {status:r.status,body:await r.text()}`).then((r) => {
      if (r.status !== 200) throw new Error(`${method} ${path}: ${r.status} ${r.body.slice(0, 400)}`)
      return JSON.parse(r.body)
    })
  // A tap on the screen itself: Android's Back ignores pages opened without one.
  const tap = async (selector) => {
    adb('shell', 'uiautomator', 'dump', '/sdcard/screen.xml')
    const screen = adb('exec-out', 'cat', '/sdcard/screen.xml').toString()
    const view = screen.match(/class="android\.webkit\.WebView"[^>]*bounds="\[(\d+),(\d+)\]/)
    if (!view) throw new Error('The app is not in front: ' + screen.slice(0, 600))
    const [x, y] = await run(`const b=document.querySelector(${JSON.stringify(selector)}).getBoundingClientRect();
      return [b.x+b.width/2,b.y+b.height/2].map((v)=>v*devicePixelRatio)`)
    adb('shell', 'input', 'tap', String(Math.round(x + Number(view[1]))), String(Math.round(y + Number(view[2]))))
    await sleep(1500)
  }
  return { run, call, tap, close: () => socket.close() }
}

const shot = async (name) => {
  await sleep(2500)
  writeFileSync(`${out}/${name}.png`, adb('exec-out', 'screencap', '-p'))
}
const provider = (status, name) => status.providers.find((p) => p.provider === name)

const field = (name, value) => `<${name}:${value.length}>${value} `
const qsos = Array.from({ length: 300 }, (_, i) =>
  field('CALL', `W${i % 10}AB${String.fromCharCode(65 + (i % 26))}`) +
  field('QSO_DATE', `202601${String(1 + (i % 28)).padStart(2, '0')}`) +
  field('TIME_ON', `${String(i % 24).padStart(2, '0')}${String(i % 60).padStart(2, '0')}00`) +
  field('BAND', '20M') + field('MODE', 'FT8') + '<EOR>').join('\n')

let app = await open()
const cpu = adb('shell', 'getprop', 'ro.product.cpu.abi').toString().trim()
console.log('device ' + cpu + ' api ' + adb('shell', 'getprop', 'ro.build.version.sdk').toString().trim())
await shot('1-painel')

await app.call('PUT', '/api/product/connections/HRDLOG', {
  values: { callsign: 'N0CALL', upload_code: 'smoke-test' },
})
check(provider(await app.call('GET', '/api/product/status'), 'HRDLOG').configured, 'logins are saved')
const keyFile = adb('exec-out', 'run-as', APP, 'cat', 'files/qso-manager/.cloud-secret-key')
check(keyFile.subarray(0, 5).toString() === 'AKS1:', 'the key file is locked by the Android Keystore')

await app.call('PUT', '/api/product/sources/HRD/adif', { content: `<EOH>\n${qsos}`, filename: 'smoke.adi' })
// HRD starts outside the comparison, as on the computer.
await app.call('PUT', '/api/product/sources/HRD/scope', { scope: 'ACTIVE' })
const log = await app.call('GET', '/api/product/log?page=1&page_size=50')
check(log.total === 300, `imported QSOs are in the log (${log.total})`)

const saved = await app.run(`const r=await fetch('/android/save?name=smoke.adi',{method:'POST',body:'x'.repeat(5e6)});return [r.status,await r.text()]`)
check(saved[0] === 200, 'a file is saved: ' + saved[1])
const listing = adb('shell', 'ls -l "/sdcard/Download/QSO Manager/"').toString()
check(/5000000 .*smoke\.adi/.test(listing), 'the whole file is in Downloads/QSO Manager')

adb('forward', `tcp:${PORT}`, `tcp:${PORT}`)
const stranger = await fetch(`http://127.0.0.1:${PORT}/api/product/status`)
check(stranger.status === 403, 'another app without the session cookie is refused')

// A made-up key: QRZ must refuse it, which proves the secure connection works.
await app.call('PUT', '/api/product/connections/QRZ', { values: { api_key: '0000-0000-0000-0000' } })
const answer = await app.run(`const r=await fetch('/api/product/connections/QRZ/test',{method:'POST'});return await r.text()`)
console.log('QRZ answered: ' + answer.slice(0, 300))
check(!/certificate|ssl|resolve|getaddrinfo/i.test(answer), 'secure connections work')
await app.call('DELETE', '/api/product/connections/QRZ')

for (const [route, name] of [['log', '2-log'], ['inbox', '3-conciliacao'], ['sources', '4-fontes'], ['tools/award', '5-master']]) {
  await app.run(`location.hash='/${route}'`)
  await shot(name)
}

app.close()
adb('shell', 'am', 'force-stop', APP)
app = await open()
check(provider(await app.call('GET', '/api/product/status'), 'HRDLOG').configured, 'logins survive a restart')
check((await app.call('GET', '/api/product/log?page=1&page_size=50')).total === 300, 'QSOs survive a restart')
const back = async () => {
  adb('shell', 'input', 'keyevent', 'BACK')
  await sleep(1500)
}
await app.tap('.u-bottom button:nth-of-type(2)')
check((await app.run('return location.hash')) === '#/log', 'a tap opens the Log')
await app.tap('.u-mobile-actions button:nth-of-type(2)')
check(await app.run(`return !!document.querySelector('[role=dialog]')`), 'a tap opens the search')
// With the keyboard open, Android's first Back only closes the keyboard.
if (/mInputShown=true/.test(adb('shell', 'dumpsys', 'input_method').toString())) await back()
console.log('windows open: ' + (await app.run(`return document.querySelectorAll('[role=dialog]').length`)))
await back()
check(!(await app.run(`return !!document.querySelector('[role=dialog]')`)), 'Back closes the search')
check((await app.run('return location.hash')) === '#/log', 'and stays in the Log')
await back()
check((await app.run('return location.hash')) !== '#/log', 'Back again returns to the previous page')
app.close()
console.log('All checks passed')
