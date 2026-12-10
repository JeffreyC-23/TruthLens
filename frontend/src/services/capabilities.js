// Shared rule for when Photo and Video can be offered.
// A missing quota has not loaded yet, so the controls stay available until the server answers.

export const VISION_UNAVAILABLE_MESSAGE = 'Photo and video checks need a vision model. Pasted text and links can still be checked against published fact-checks and Wikipedia.'

export const FREE_CHECK_MESSAGE = 'Text and links use published fact-checks and Wikipedia until you add an API key.'

export const PAUSED_MESSAGE = 'Analysis is paused because of continuous use. An admin can resume it.'

export function mediaInputsEnabled(quota) {
  if (!quota) return true
  if (quota.paused) return false
  if (quota.mode === 'free_check') return false
  return quota.vision !== false
}

export function checkerNotice(quota) {
  if (!quota) return ''
  if (quota.paused) return PAUSED_MESSAGE
  if (quota.mode === 'free_check') return FREE_CHECK_MESSAGE
  if (quota.vision === false) return VISION_UNAVAILABLE_MESSAGE
  return ''
}
