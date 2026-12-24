const assert = require('node:assert/strict')
const fs = require('node:fs')
const vm = require('node:vm')
const html = fs.readFileSync('app/src/main/assets/index.html', 'utf8')
const nodes = {wallet: {}, toggle: {}}
const canvas = {clientWidth: 320, getContext: () => new Proxy({}, {get: () => () => {}})}
const requests = []
const document = {
  getElementById: id => nodes[id] ||= {},
  querySelector: () => canvas,
  addEventListener(event, callback) { this[event] = callback }
}
const context = {
  document, window: {addEventListener() {}}, location: {pathname: '/test'},
  setInterval(callback) { document.poll = callback },
  fetch(path, options) {
    const {action} = JSON.parse(options.body)
    return new Promise(resolve => requests.push({action, resolve}))
  }
}
vm.runInNewContext(html.split('<script>')[1].split('</script>')[0], context)

async function respond(action, active) {
  const request = requests.shift()
  assert.equal(request.action, action)
  request.resolve({ok: true, json: () => ({active, seconds: 0, speed: null})})
  await new Promise(resolve => setImmediate(resolve))
}

async function test() {
  await respond('state', false)
  nodes.wallet.value = '4' + '1'.repeat(94)
  nodes.toggle.onclick()
  await respond('start', true)
  document.poll()
  nodes.toggle.onclick()
  await respond('state', true)
  await respond('stop', false)
  assert.equal(nodes.wallet.disabled, false)
  nodes.toggle.onclick()
  document.hidden = true
  document.visibilitychange()
  await respond('start', true)
  await respond('stop', false)
  await respond('stop', false)
  assert.equal(nodes.toggle.textContent, 'Iniciar minería')
  assert.equal(requests.length, 0)
}
test().catch(error => { console.error(error); process.exitCode = 1 })
