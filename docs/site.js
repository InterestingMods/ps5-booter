'use strict'
const q = selector => document.querySelector(selector)
const repo = 'https://github.com/InterestingMods/ps5-booter'
const setup = repo+'/blob/main/SETUP.md'
const clone = 'git clone '+repo+'.git\ncd ps5-booter'
const add = q('#haAdd').href
const guides = {
  pi: {
    title:'Start with a dedicated Pi',
    intro:'Use Raspberry Pi OS or Debian with compatible Bluetooth. Have a DualSense already paired to the PS5 handy. Keyboard mode changes Bluetooth settings for the whole machine. Keep other Bluetooth devices on a different host.',
    steps:[
      ['Install on the Pi','Open a terminal on the Pi and run these commands as your regular user. Keep the project folder in place after installation.',
       'sudo apt update\nsudo apt install -y git python3 python3-dbus python3-gi bluez iputils-ping\n'+clone+'\n./install-web --lan --keyboard'],
      ['Open the link printed in the terminal','Use a browser on your home network. Sign in as <b>booter</b>. For the password, copy just the value after <code>BOOTER_PASSWORD=</code> from the file below. Keep it private.',
       'cat ~/.config/ps5-booter/web.env'],
      ['Find the console and controller','On the PS5, open <b>Settings → Network → Connection Status → View Connection Status</b>. Enter the IPv4 address in Booter. Start with 20 seconds. You can change the boot delay later under Macro. Unplug your controller and hold PS until the lights go out. Hold Create + PS until the light bar flashes. Choose <b>Scan via Bluetooth</b> and select your controller. You can also use a USB data cable.'],
      ['Pair the keyboard once','On your PS5, open <b>Settings → Accessories → General → Bluetooth Accessories</b>. In Booter choose <b>Start pairing</b>. Pick the keyboard on the TV. Enter a six-digit code in Booter only if the TV shows one. Save your settings.'],
      ['Try your first cold boot','Turn the console completely off. Wait for the light to go dark and leave the controller off. In Booter, tap <b>Turn on PS5</b> once. After the first test, open <b>Macro</b> if you want to add button presses.']
    ]
  },
  ha: {
    title:'Choose one Home Assistant app',
    intro:'Use Bridge if you already have a Pi or Linux server running Booter. Choose Local only if your Home Assistant machine has its own spare, compatible Bluetooth adapter near the TV.',
    steps:[
      ['Add the app repository','Open <a href="'+add+'">Add to Home Assistant ↗</a> and confirm the repository. Open the app store and install <b>PS5 Booter Bridge</b> or <b>PS5 Booter Local</b>.'],
      ['Bridge · Connect your existing Pi','Start with the Raspberry Pi guide if you haven’t set up your Pi yet. In Bridge → Configuration, enter the Pi’s IP without a port and the Booter password from the Pi. Save, start the app and open its web UI. Your existing settings will be there.','hostname -I\ncat ~/.config/ps5-booter/web.env'],
      ['Bridge · Add the dashboard device','Start the Mosquitto broker app, then configure MQTT under <b>Settings → Devices &amp; services</b>. In MQTT → Devices, look for PS5 Booter. Edit your dashboard and choose <b>Add card → By entity</b>. Select Turn on and Console status. <a href="'+repo+'/blob/main/ps5_booter/DOCS.md">See the alternative without MQTT ↗</a>'],
      ['Local · Use the Home Assistant radio','This experimental power-only option needs a dedicated Broadcom or Cypress Bluetooth Classic adapter on hci0. Avoid the radio used by locks or sensors. Start Local and open the web UI. Enter the PS5’s IPv4 address and its Bluetooth address, then connect your DualSense by USB or type its Bluetooth address. <a href="'+repo+'/blob/main/ps5_booter_local/DOCS.md">Local guide ↗</a>']
    ]
  },
  docker: {
    title:'Run the web panel with Docker',
    intro:'Choose the command for your host. You’ll need Git, Docker and Compose. Docker Desktop connects to a Linux Bluetooth server. Native Linux can send a wake directly with compatible hardware.',
    steps:[
      ['Linux · Run the power server','Use a dedicated compatible Bluetooth adapter. You’ll need the console and controller Bluetooth addresses. For keyboard pairing and macros, use the Raspberry Pi guide instead.',clone+'\n./start --lan'],
      ['Linux · Open the panel','Follow the address printed in the terminal. Sign in as <b>booter</b> with the password below. Fill in the console IP and Bluetooth addresses, then save. Keep this HTTP service on a trusted LAN.','cat .booter-password'],
      ['Mac or Windows · Connect to a Linux server','Run this in a new project folder on your desktop. Open <a href="http://localhost:8770">localhost:8770</a> and enter your Linux server’s local IP and Booter password.',clone+'\ndocker compose up --build']
    ]
  }
}

function terminal(code) {
  const box=document.createElement('div')
  box.className='term'
  const bar=document.createElement('div')
  bar.className='tbar'
  const label=document.createElement('span')
  label.textContent='Terminal'
  const copy=document.createElement('button')
  copy.type='button'
  copy.className='copyCode'
  const idle='Copy'
  copy.textContent=idle
  const pre=document.createElement('pre')
  pre.textContent=code
  copy.onclick=async()=>{
    try {
      await navigator.clipboard.writeText(code)
      copy.textContent='Copied ✓'
      copy.classList.add('ok')
    } catch {
      window.getSelection().selectAllChildren(pre)
      copy.textContent='Selected · press Ctrl/Cmd + C'
    }
    setTimeout(()=>{copy.textContent=idle;copy.classList.remove('ok')},2200)
  }
  bar.append(label,copy)
  box.append(bar,pre)
  return box
}

function render(path) {
  const {title,intro,steps}=guides[path]
  document.querySelectorAll('[data-path]').forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.path===path)))
  const guide=q('#guide')
  guide.innerHTML='<h3>'+title+'</h3><p>'+intro+'</p>'
  const list=document.createElement('ol')
  list.className='timeline'
  steps.forEach(([name,text,code])=>{
    const item=document.createElement('li')
    item.innerHTML='<h4>'+name+'</h4><p>'+text+'</p>'
    if (code) item.append(terminal(code))
    list.append(item)
  })
  const more=document.createElement('a')
  more.className='textLink'
  more.href=setup
  more.textContent='Full instructions on GitHub ↗'
  guide.append(list,more)
}
document.querySelectorAll('[data-path]').forEach(button=>button.onclick=()=>render(button.dataset.path))
render('pi')

let count=5
function tiles(delta) {
  count=Math.max(0,Math.min(5,count+delta))
  q('#moves').textContent=q('#times').textContent=count
  q('#minus').disabled=count===0
  q('#plus').disabled=count===5
  q('#tiles').replaceChildren(...['◈','♫','◉','≋','✦','▶'].map((symbol,i)=>{
    const tile=document.createElement('span')
    tile.textContent=symbol
    if (i===count) tile.className='selected'
    return tile
  }))
}
q('#minus').onclick=()=>tiles(-1)
q('#plus').onclick=()=>tiles(1)
tiles(0)

const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms))
q('#demo').onclick=async()=>{
  const visual=q('.visual')
  q('#demo').disabled=true
  visual.classList.add('play')
  for (const label of ['Sending wake…','Booting…']) {
    q('#demoText').textContent=label
    await pause(1350)
  }
  visual.classList.replace('play','done')
  q('#demoText').textContent='PS5 is on ✓'
  await pause(1800)
  q('#demoText').textContent='Turn on PS5'
  visual.classList.remove('done')
  q('#demo').disabled=false
}
