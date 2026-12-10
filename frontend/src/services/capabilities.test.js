import assert from 'node:assert/strict'
import test from 'node:test'

import { checkerNotice, mediaInputsEnabled, FREE_CHECK_MESSAGE, PAUSED_MESSAGE, VISION_UNAVAILABLE_MESSAGE } from './capabilities.js'

test('photo and video stay available before the server answers', () => {
  assert.equal(mediaInputsEnabled(null), true)
  assert.equal(mediaInputsEnabled(undefined), true)
})

test('photo and video stay available when a commercial key is configured', () => {
  assert.equal(mediaInputsEnabled({ vision: true }), true)
})

test('photo and video are disabled for a free check', () => {
  assert.equal(mediaInputsEnabled({ vision: false }), false)
  assert.equal(mediaInputsEnabled({ vision: true, mode: 'free_check' }), false)
  assert.equal(mediaInputsEnabled({ vision: true, paused: true }), false)
})

test('the notice explains a free check, a pause, and a server without vision', () => {
  assert.equal(checkerNotice({ mode: 'free_check', vision: false }), FREE_CHECK_MESSAGE)
  assert.equal(checkerNotice({ paused: true, mode: 'free_check' }), PAUSED_MESSAGE)
  assert.equal(checkerNotice({ vision: false, mode: 'full' }), VISION_UNAVAILABLE_MESSAGE)
  assert.equal(checkerNotice({ vision: true, mode: 'full' }), '')
})
