'use strict'
const q = selector => document.querySelector(selector)
const tabs = [...document.querySelectorAll('#steps button')]
const pages = [...document.querySelectorAll('.step')]
const notice = q('#notice')
let step = 0, session = '', timer, busy = false, saved = {}, keyboard = {}
const normalize = value => value.trim().toUpperCase().replaceAll('-',':')
const addressOK = value => /^([A-F0-9]{2}:){5}[A-F0-9]{2}$/.test(value) &&
  !['00:00:00:00:00:00','FF:FF:FF:FF:FF:FF'].includes(value)

async function api(path, body) {
  const response = await fetch(path, body === undefined ? {cache:'no-store'} : {
    method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)
  })
  if (response.status === 409) throw Error('Finish the Bluetooth scan, pairing or running macro first.')
  if (!response.ok) throw Error('Check your settings and the connection to the Bluetooth server.')
  return response.json()
}

function fields() {
  return {ip:q('#ip').value.trim(),delay:Number(q('#delay').value),
    controller:normalize(q('#padMac').value),console:normalize(q('#consoleMac').value)}
}

function validate(index) {
  const data = fields()
  if (index === 0) {
    const parts = data.ip.split('.')
    const [a,b] = parts.map(Number)
    if (parts.length !== 4 || !parts.every(v=>/^(0|[1-9]\d{0,2})$/.test(v) && Number(v)<256) ||
        !(a===10 || (a===192 && b===168) || (a===172 && b>=16 && b<=31)))
      return 'Enter a local IPv4 address, such as 192.168.1.50.'
    if (!Number.isInteger(data.delay) || data.delay<1 || data.delay>180) return 'Use 1 to 180 seconds.'
  }
  if (index === 1 && !addressOK(data.controller)) return 'Find a controller or enter its Bluetooth address.'
  if (index === 2 && !addressOK(data.console)) return 'Pair the keyboard or enter the PS5 Bluetooth address.'
  if (index === 2 && data.controller===data.console) return 'The console and controller need different addresses.'
  return ''
}

function showStep(index) {
  if (session) return
  for (let i=0; i<index; i++) {
    const issue = validate(i)
    if (issue) { index=i; notice.textContent=issue; break }
  }
  step=index
  tabs.forEach((tab,i)=>{
    tab.setAttribute('aria-current', i===step ? 'step' : 'false')
    tab.dataset.done=String(i<step)
    pages[i].hidden=i!==step
  })
  q('#back').hidden=step===0
  q('#next').textContent=step===2?'Save settings':'Continue'
  if (step===2) checkKeyboard()
}

let powerPoll, powerVersion=0, radioReady=true, waking=false, powerState=''
function syncPowerButton() {
  const alreadyOn=powerState==='on'||powerState==='connected via Bluetooth'
  q('#wake').hidden=alreadyOn && !waking
  q('#wake').disabled=waking || !radioReady || !powerState || alreadyOn
  q('#ready').dataset.waking=String(waking)
  q('#ready').dataset.power=alreadyOn?'on':''
}
async function refreshPower() {
  clearTimeout(powerPoll)
  const version=++powerVersion
  if (document.hidden || q('#ready').hidden || q('#setupPanel').hidden) return
  let result
  try { result=(await api('power')).power }
  catch { result='unavailable' }
  if (version!==powerVersion) return
  powerState=result
  const label=q('#consolePower')
  const states={
    'on':['On','on'],
    'standby':['Rest mode','rest'],
    'connected via Bluetooth':['Connected via Bluetooth','on'],
    'off or unreachable':['Off or unreachable',''],
    'reachable':['Responds to ping · power unconfirmed','']
  }
  const [text,mode]=states[result]||['Status unavailable','']
  label.textContent=text
  label.dataset.mode=mode
  syncPowerButton()
  powerPoll=setTimeout(refreshPower,waking?5000:15000)
}
document.addEventListener('visibilitychange',refreshPower)
q('#copyCard').onclick=async()=>{
  const yaml=q('#cardYaml')
  try {
    await navigator.clipboard.writeText(yaml.value)
    q('#copyCard').textContent='Copied'
  } catch {
    yaml.focus()
    yaml.select()
    q('#copyCard').textContent='Selected · use Copy'
  }
}
function displaySaved(data) {
  const editingDelay=draft && q('#macroDelay').valueAsNumber!==saved.delay
  saved=data
  if (draft) {
    if (!editingDelay) q('#macroDelay').value=saved.delay
    summary()
  }
  q('#savedIp').textContent=data.ip+' · '+data.delay+' second boot delay'
  q('#ready').hidden=false
  q('#wizard').hidden=true
  refreshPower()
}

let nativeRadio = false
async function platform() {
  const info = await api('runtime')
  q('#haInstall').hidden=!!info.homeAssistant || window.self!==window.top || location.pathname.includes('hassio_ingress')
  if (info.mqtt) { q('#dashboardGuide').hidden=false; q('#deviceInfo').hidden=false; q('#deviceInfo').textContent=info.mqtt }
  if (!info.native && !info.desktop) return
  nativeRadio = info.native
  if (nativeRadio) {
    q('#radioInfo').textContent=info.message
    q('#runtimeAction').onclick=()=>platform().catch(err=>notice.textContent=err.message)
    radioReady=info.available
    syncPowerButton()
    q('#steps button:last-child').innerHTML='<b>3</b> Address'
    q('#haInstall').hidden=true
    q('#btGuide').hidden=true
    q('#usbGuide').open=true
  } else if (!info.tunnel) {
    q('#radioInfo').textContent='Connected to your Bluetooth server'
    q('#runtimeAction').textContent='Disconnect'
    q('#runtimeAction').onclick=async()=>{await api('disconnect',{});location.reload()}
  } else return
  q('#runtime').hidden=false
}
async function init() {
  await platform().catch(()=>{})
  saved=await api('setup')
  q('#ip').value=saved.ip
  q('#delay').value=saved.delay
  q('#consoleMac').value=saved.console||''
  q('#padMac').value=saved.controller||''
  if (saved.console && saved.controller) displaySaved(saved)
  else showStep(0)
}

q('#editSetup').onclick=()=>{
  q('#ready').hidden=true
  q('#wizard').hidden=false
  showStep(0)
}
tabs.forEach((tab,i)=>tab.onclick=()=>{notice.textContent='';showStep(i)})
q('#back').onclick=()=>{notice.textContent='';showStep(step-1)}
q('#configuration').onsubmit=async e=>{
  e.preventDefault()
  if (session) return
  notice.textContent=validate(step)
  if (notice.textContent) return
  if (step<2) return showStep(step+1)
  q('#next').disabled=true
  try {
    displaySaved(await api('setup',fields()))
    q('#powerResult').textContent='Settings saved.'
  } catch(err) { notice.textContent=err.message }
  finally { q('#next').disabled=false }
}
q('#check').onclick=async()=>{
  notice.textContent=validate(0)
  if (notice.textContent) return
  q('#check').disabled=true
  q('#details').textContent='Checking Bluetooth and network…'
  try {
    const {ip,delay}=fields()
    const info=await api('check',{ip,delay})
    const power=info.power==='off or unreachable'?'No network reply. Check the IP. You can continue with the boot timer.':'Console '+info.power
    q('#details').textContent=power+' · '+info.adapter
  } catch(err) { q('#details').textContent=err.message }
  finally { q('#check').disabled=false }
}
q('#wake').onclick=async()=>{
  waking=true
  syncPowerButton()
  q('#editSetup').disabled=true
  const out=q('#powerResult')
  out.textContent='Sending wake request…'
  try {
    const result=await api('wake',saved)
    out.textContent=result.message
    refreshPower()
    if (result.running) {
      for (let i=0;i<270;i++) {
        await new Promise(done=>setTimeout(done,2000))
        const macro=await api('macro')
        out.textContent=macro.status || result.message
        if (!macro.active) break
      }
    } else if (result.message==='Wake request accepted.') {
      for (let i=saved.delay;i>0;i--) {
        out.textContent='Wake request accepted. Check the TV in '+i+'s.'
        await new Promise(done=>setTimeout(done,1000))
      }
      out.textContent='Boot timer finished. Check the TV.'
    }
  } catch(err) { out.textContent=err.message }
  finally { waking=false; q('#editSetup').disabled=false; syncPowerButton(); refreshPower() }
}

function choice(parent,label,action) {
  const button=document.createElement('button')
  button.type='button'
  button.textContent=label
  button.onclick=action
  parent.append(button)
}
let btTimer, btSession=0
const btResults=q('#btResults')
function scanning(on) {
  for (const el of [...tabs,q('#macroTab'),q('#back'),q('#next'),q('#scan'),q('#padMac')]) el.disabled=on
  q('#scanBt').hidden=on
  q('#stopBt').hidden=!on
}
async function stopScan(message) {
  btSession++
  clearTimeout(btTimer)
  try { await api('controllers',{action:'stop'}) }
  catch { message+=' The scan will close automatically.' }
  scanning(false)
  btResults.textContent=message
}
q('#stopBt').onclick=()=>stopScan('Scan stopped.')
q('#scanBt').onclick=async()=>{
  const id=++btSession
  const start=Date.now()
  let seen=''
  scanning(true)
  notice.textContent=''
  btResults.textContent='Searching for nearby controllers…'
  try {
    async function poll(action) {
      const data=await api('controllers',{action})
      if (id!==btSession) return
      const devices=data.devices.filter(d=>d.source==='Bluetooth')
      const signature=JSON.stringify(devices)
      if (signature!==seen || !data.active) {
        seen=signature
        btResults.replaceChildren()
        if (devices.length) {
          btResults.textContent='Choose the controller you put in pairing mode.'
          for (const d of devices) choice(btResults,d.model+' · '+d.address,()=>{
            q('#padMac').value=d.address
            notice.textContent=''
            stopScan('Address added. Hold PS until the lights go out, then press PS to reconnect to the console. Select Continue.')
          })
        } else {
          btResults.textContent=data.error || (data.active?'Scanning for up to 18 seconds… Keep the light bar flashing.':'No controller found. Move closer to the Pi and try Create + PS again, or use a USB data cable.')
        }
      }
      if (!data.active) return scanning(false)
      if (Date.now()-start>26000) return stopScan('Scan timed out. Try again or use USB.')
      btTimer=setTimeout(()=>poll('status').catch(failed),850)
    }
    function failed(err) {
      if (id===btSession) { scanning(false); btResults.textContent=err.message }
    }
    await poll('start')
  } catch(err) {
    if (id===btSession) { scanning(false);btResults.textContent=err.message }
  }
}
q('#scan').onclick=async()=>{
  const list=q('#devices')
  q('#scan').disabled=true
  list.textContent='Looking for a USB controller…'
  try {
    const {devices}=await api('controllers')
    list.textContent=devices.length?'':'No DualSense found. Try a USB data cable on the Bluetooth server, then scan again.'
    for (const d of devices) {
      const select=()=>{
        q('#padMac').value=d.address
        list.textContent=d.model+' found on '+d.source+'. You can unplug it now.'
        notice.textContent=''
      }
      if (devices.length===1 && (!fields().controller || fields().controller===d.address)) select()
      else choice(list,d.model+' · '+d.source+' · '+d.address,select)
    }
  } catch(err) { list.textContent=err.message }
  finally { q('#scan').disabled=false }
}

async function checkKeyboard() {
  q('#recheck').disabled=true
  q('#pairStatus').textContent=''
  q('#checkResult').textContent='Checking Bluetooth…'
  try { await refreshKeyboard() }
  catch(err) {
    q('#bond').textContent=err.message
    q('#keyboardCheck').hidden=nativeRadio
    q('#checkResult').textContent='Could not check the Bluetooth server.'
  } finally { q('#recheck').disabled=false }
}
q('#recheck').onclick=checkKeyboard

async function refreshKeyboard() {
  q('#startPair').disabled=true
  q('#bond').textContent='Checking saved pairings…'
  keyboard=await api('keyboard')
  if (nativeRadio) {
    pages[2].querySelector('h2').textContent='Enter the PS5 Bluetooth address'
    q('#pairIntro').hidden=true
    q('#bond').textContent='Use the console’s Bluetooth address. For guided keyboard pairing, use the Linux installer on a dedicated Bluetooth host.'
    q('#consoleMac').placeholder='AA:BB:CC:DD:EE:FF'
    q('#pairGuide').hidden=q('#startPair').hidden=true
    return
  }
  q('#known').replaceChildren()
  q('#alias').textContent=keyboard.name||'PS5 Booter Keyboard'
  const paired=keyboard.paired && saved.console===fields().console
  q('#pairGuide').hidden=paired || !keyboard.available
  q('#startPair').hidden=!keyboard.available || paired
  q('#keyboardCheck').hidden=false
  q('#pairHelp').hidden=!keyboard.available
  q('#keyboardCheck').dataset.ready=String(!keyboard.problem && !keyboard.warning)
  q('#checkResult').textContent=keyboard.problem || keyboard.warning ||
    'hci0 is on and the keyboard profile is ready. Select the keyboard on the TV to test pairing.'
  q('#startPair').disabled=!!keyboard.problem || !keyboard.powered
  q('#startPair').textContent='Start pairing'
  q('#bond').textContent=paired?'Already paired. You can save without another code.':
    !keyboard.available?'Enter the console’s Bluetooth address below for power only.':'Leave the PS5 address blank to learn it during first pairing.'
  if (paired) choice(q('#known'),'Show pairing steps',()=>{
    q('#pairGuide').hidden=q('#startPair').hidden=false
    q('#known').replaceChildren()
  })
  for (const mac of keyboard.consoles) {
    if (mac!==fields().console) choice(q('#known'),'Use saved PS5 · '+mac,()=>{
      q('#consoleMac').value=mac
      q('#bond').textContent='Using a saved pairing. No code needed.'
      q('#known').replaceChildren()
    })
  }
}

function pairingMode(active) {
  for (const el of [...tabs,q('#macroTab'),q('#next'),q('#back'),q('#startPair'),q('#recheck'),q('#consoleMac')])
    el.disabled=active
  q('#stopPair').hidden=!active
  q('#keyboardCheck').hidden=active
  q('#known').hidden=active
  if (!active) {
    session=''
    q('#challenge').hidden=true
    q('#pin').value=''
    clearTimeout(timer)
  }
}

async function pair(action,extra={}) {
  if (busy) return
  busy=true
  clearTimeout(timer)
  const status=q('#pairStatus')
  if (action==='start') {
    pairingMode(true)
    status.textContent='Opening a temporary pairing window…'
  }
  try {
    const event=await api('pair',{action,token:session,...extra})
    if (event.token) session=event.token
    const messages={
      starting:'Preparing Bluetooth…',
      waiting:'Pairing is open for up to 110 seconds. Select the keyboard on the PS5.',
      code:'Enter the code from your TV. '+(event.seconds ?? 25)+' seconds left.',
      verifying:'Waiting for the PS5 to confirm…',
      closing:'Closing pairing…',
      cancelled:'Pairing cancelled. You can start again.',
      timeout:'Pairing expired. Start again to request a new code.',
      paired:'Keyboard paired. Save your settings below.'
    }
    status.textContent=event.message||messages[event.phase]||'Pairing ended.'
    if (['timeout','error','cancelled'].includes(event.phase)) q('#startPair').textContent='Try pairing again'
    if (event.phase==='paired') {
      q('#consoleMac').value=event.address
      q('#startPair').hidden=true
      q('#pairGuide').hidden=true
      q('#bond').textContent='The server saved your pairing.'
      notice.textContent=''
    }
    if (event.phase==='code' && q('#challenge').hidden) {
      q('#challenge').hidden=false
      q('#pin').focus()
    } else if (event.phase!=='code') q('#challenge').hidden=true
    if (['starting','waiting','code','verifying','closing'].includes(event.phase))
      timer=setTimeout(()=>pair('status'),700)
    else {
      pairingMode(false)
      if (event.phase==='paired') q('#keyboardCheck').hidden=q('#pairHelp').hidden=true
    }
  } catch(err) {
    status.textContent=err.message+' Pairing closes automatically.'
    pairingMode(false)
  } finally { busy=false }
}
q('#startPair').onclick=()=>{
  const console=fields().console
  if (console && !addressOK(console)) { notice.textContent='Clear the PS5 address or enter a valid one.';return }
  pair('start',{console})
}
q('#stopPair').onclick=()=>pair('cancel')
q('#sendPin').onclick=()=>{
  if (busy) return
  const input=q('#pin')
  if (!/^[0-9]{6}$/.test(input.value)) { input.focus();q('#pairStatus').textContent='Enter all six digits.'; return }
  const code=input.value
  input.value=''
  pair('code',{code})
}
q('#pin').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();q('#sendPin').click()}}
const initialized=init().catch(err=>notice.textContent=err.message)

let original, preset, draft
const names = {enter:'Enter / X',up:'↑ Up',down:'↓ Down',left:'← Left',right:'→ Right',escape:'Esc / Back',pause:'Pause / PS'}
function showMacro(open) {
  q('#setupPanel').hidden=open
  q('#macroPanel').hidden=!open
  q('#setupTab').classList.toggle('active',!open)
  q('#macroTab').classList.toggle('active',open)
}
showMacro(false)
q('#setupTab').onclick=()=>{ showMacro(false); refreshPower() }
let macroBusy=false
function sameSteps(a,b) {
  return a.length===b.length && a.every((s,i)=>
    s.key===b[i].key && s.wait===b[i].wait && s.count===b[i].count)
}
function macroDirty() {
  return draft && (!sameSteps(draft,original) || q('#macroDelay').valueAsNumber!==saved.delay)
}
function setMacroBusy(value) {
  macroBusy=value
  q('#macroPanel .panel').inert=value
  q('#setupTab').disabled=value
}
async function readMacro() {
  const [data,config]=await Promise.all([api('macro'),api('setup')])
  const editingSetup=!q('#wizard').hidden && q('#delay').valueAsNumber!==saved.delay
  saved=config
  if (!editingSetup) q('#delay').value=config.delay
  q('#savedIp').textContent=config.ip+' · '+config.delay+' second boot delay'
  q('#macroDelay').value=config.delay
  q('#macroDelay').disabled=false
  original=data.steps
  preset=data.preset
  q('#macroHint').textContent=data.supported?
    'Your keyboard is ready. Saving changes the next boot.':
    'You can save steps here. Running them needs a paired Linux keyboard server. This setup currently supports power only.'
  loadSteps(original)
}
async function openMacro() {
  if (macroBusy || macroDirty()) return
  setMacroBusy(true)
  try {
    await initialized
    await readMacro()
  } catch {
    q('#macroHint').textContent='Could not refresh the saved macro. Check your server and reopen Macro.'
  } finally {
    setMacroBusy(false)
  }
}
q('#macroTab').onclick=()=>{showMacro(true);openMacro()}
document.addEventListener('visibilitychange',()=>{
  if (!document.hidden && !q('#macroPanel').hidden) openMacro()
})
q('#macroDelay').oninput=summary
q('#defaultDelay').onclick=()=>{
  q('#macroDelay').value=20
  summary()
}
function summary() {
  const delay=q('#macroDelay').valueAsNumber
  const delayOK=Number.isInteger(delay) && delay>=1 && delay<=180
  const total=draft.reduce((sum,s)=>sum+s.count,0)
  const waits=draft.reduce((sum,s)=>sum+s.wait,0)
  const valid=total<=80 && waits<=180 && draft.every(s=>Number.isInteger(s.count) && s.count>=1 && s.count<=20 && Number.isInteger(s.wait) && s.wait>=0 && s.wait<=60)
  q('#summary').textContent=!delayOK?'Enter a whole number from 1 to 180 seconds.':!valid?'Use 1–20 presses and 0–60 seconds per step. Limit the full macro to 80 presses and 180 seconds of waits.':
    total?total+' presses · '+waits+'s of waits after the '+delay+'s boot delay':'Power only · No keys will be sent.'
  for (const [id,steps] of [['none',[]],['login',preset.slice(0,2)],['media',preset]])
    q('#'+id).setAttribute('aria-pressed',String(sameSteps(draft,steps)))
  const unchanged=!macroDirty()
  q('#saveMacro').disabled=!delayOK||!valid||unchanged
  q('#resetMacro').disabled=unchanged
  q('#addStep').disabled=draft.length>=32
  q('#macroFeedback').textContent=unchanged?'Saved on your server.':'Unsaved changes'
  q('#macroPanel').dataset.dirty=String(!unchanged)
  route(delay)
}
const glyphs={enter:'Enter',up:'↑',down:'↓',left:'←',right:'→',escape:'Esc',pause:'PS'}
function route(delay) {
  const box=q('#route')
  const chip=(text,cls)=>{
    const el=document.createElement('span')
    el.className=cls
    el.textContent=text
    box.append(el)
    return el
  }
  box.replaceChildren()
  chip('Power on','chip start')
  if (Number.isInteger(delay) && delay>0) chip(delay+'s','wait')
  if (!draft.length) return chip('No keys · power only','empty')
  for (const s of draft) {
    if (s.wait>0) chip(s.wait+'s','wait')
    const key=chip(glyphs[s.key]||s.key,'chip')
    if (s.count>1) {
      const times=document.createElement('i')
      times.textContent='×'+s.count
      key.append(times)
    }
  }
}
function loadSteps(steps) {
  draft=steps.map(({key,wait,count})=>({key,wait,count}))
  const list=q('#sequence')
  list.replaceChildren()
  draft.forEach((step,i)=>{
    const row=document.createElement('li')
    row.innerHTML='<small></small><label>Key<select></select></label><label>Wait (s)<input type="number" autocomplete="off" min="0" max="60"></label><label>Presses<input type="number" autocomplete="off" min="1" max="20"></label><div class="stepButtons"></div>'
    row.querySelector('small').textContent=i+1
    const select=row.querySelector('select')
    for (const [key,name] of Object.entries(names)) select.add(new Option(name,key))
    select.value=step.key
    select.onchange=()=>{step.key=select.value;summary()}
    row.querySelectorAll('input').forEach((field,n)=>{
      const prop=n?'count':'wait'
      field.value=step[prop]
      field.oninput=()=>{step[prop]=field.valueAsNumber;summary()}
    })
    for (const [label,delta] of [['↑',-1],['↓',1],['✕',0]]) {
      const button=document.createElement('button')
      button.type='button'
      button.textContent=label
      button.title=delta===0?'Remove step':delta<0?'Move up':'Move down'
      button.setAttribute('aria-label',(delta===0?'Remove':delta<0?'Move up':'Move down')+' step '+(i+1))
      button.disabled=i+delta<0||i+delta>=draft.length
      button.onclick=()=>{
        draft.splice(i,1)
        if(delta) draft.splice(i+delta,0,step)
        loadSteps(draft)
      }
      row.querySelector('.stepButtons').append(button)
    }
    list.append(row)
  })
  summary()
}
q('#media').onclick=()=>loadSteps(preset)
q('#login').onclick=()=>loadSteps(preset.slice(0,2))
q('#none').onclick=()=>loadSteps([])
q('#resetMacro').onclick=()=>{
  q('#macroDelay').value=saved.delay
  loadSteps(original)
}
q('#addStep').onclick=()=>{
  loadSteps([...draft,{key:'enter',wait:1,count:1}])
  q('#sequence li:last-child select').focus()
}
q('#saveMacro').onclick=async()=>{
  if (macroBusy || !draft) return
  const steps=draft.map(step=>({...step}))
  const delay=q('#macroDelay').valueAsNumber
  setMacroBusy(true)
  q('#macroFeedback').textContent='Saving…'
  let written=false
  try {
    await api('macro',delay===saved.delay ? steps : {steps,delay})
    written=true
    await readMacro()
    if (!sameSteps(original,steps) || saved.delay!==delay)
      q('#macroFeedback').textContent='The server has different values. Review the latest settings above.'
  } catch(err) {
    if (written) {
      original=steps
      saved.delay=delay
      q('#delay').value=delay
      summary()
    }
    q('#macroFeedback').textContent=written?'Could not verify the save. Reopen Macro to check.':err.message
  } finally {
    setMacroBusy(false)
  }
}
