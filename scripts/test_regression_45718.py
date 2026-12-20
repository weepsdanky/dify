import subprocess
import unittest
from pathlib import Path


class ClipboardFocusTest(unittest.TestCase):
    def test_fallback_restores_focus(self):
        script = r"""
import assert from 'node:assert/strict'
import { writeTextToClipboard } from './web/utils/clipboard.ts'

class HTMLElement {
  constructor(tagName) {
    this.tagName = tagName
    this.style = {}
    this.isConnected = false
    this.focusCalls = []
  }
  focus(options) {
    assert.ok(this.isConnected)
    this.focusCalls.push(options)
    document.activeElement = this
    if (this.tagName === 'BUTTON' && !options?.preventScroll)
      window.scrollY = 0
  }
  select() {
    this.selected = true
  }
}

globalThis.HTMLElement = HTMLElement
globalThis.window = { isSecureContext: true, scrollY: 0 }
Object.defineProperty(globalThis, 'navigator', {
  configurable: true,
  value: { clipboard: { async writeText() { throw new Error('Denied') } } },
})

for (const outcome of ['success', 'failure', 'throw']) {
  for (const detached of [false, true]) {
    const body = new HTMLElement('BODY')
    body.isConnected = true
    const children = new Set()
    body.appendChild = element => {
      children.add(element)
      element.isConnected = true
    }
    body.removeChild = element => {
      assert.ok(children.delete(element))
      element.isConnected = false
      if (document.activeElement === element)
        document.activeElement = body
    }
    const button = new HTMLElement('BUTTON')
    let copyCalls = 0
    globalThis.document = {
      body,
      activeElement: body,
      createElement: tag => new HTMLElement(tag.toUpperCase()),
      execCommand(command) {
        copyCalls++
        assert.equal(command, 'copy')
        assert.equal(this.activeElement.tagName, 'TEXTAREA')
        assert.equal(this.activeElement.value, 'Copy this text')
        assert.equal(this.activeElement.selected, true)
        if (detached) body.removeChild(button)
        if (outcome === 'throw') throw new Error('Copy exception')
        return outcome === 'success'
      },
    }
    body.appendChild(button)
    button.focus()
    window.scrollY = 240
    const result = writeTextToClipboard('Copy this text')
    if (outcome === 'success')
      await result
    else
      await assert.rejects(result, { message: outcome === 'throw' ? 'Copy exception' : 'document.execCommand failed' })
    assert.equal(copyCalls, 1)
    assert.equal(document.activeElement, detached ? body : button)
    assert.equal(window.scrollY, 240)
    assert.equal(children.size, detached ? 0 : 1)
    assert.equal(button.focusCalls.length, detached ? 1 : 2)
    if (!detached)
      assert.deepEqual(button.focusCalls[1], { preventScroll: true })
  }
}
"""
        result = subprocess.run(
            ["node", "--experimental-strip-types", "--input-type=module", "-e", script],
            cwd=Path.cwd(),
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
