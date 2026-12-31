const FIRST_DELAY_MS = 60 * 1000;
const INTERVAL_MS = 10 * 60 * 1000;
const TIMEOUT_MS = 10 * 1000;

let firstTimer = null;
let intervalTimer = null;

function isEnabled() {
  return process.env.KEEP_ALIVE_ENABLED === 'true';
}

function isVerbose() {
  return process.env.KEEP_ALIVE_VERBOSE === 'true';
}

async function pingHealth(options = {}) {
  const { forceLog = false } = options;
  const baseUrl = process.env.BASE_URL;
  if (!baseUrl) return;

  const url = baseUrl.replace(/\/+$/, '') + '/health';
  const startedAt = Date.now();
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), TIMEOUT_MS);

  try {
    const response = await fetch(url, { method: 'GET', signal: controller.signal });
    const duration = Date.now() - startedAt;

    if (!response.ok) {
      console.warn('[keepAlive] GET ' + url + ' -> ' + response.status + ' in ' + duration + 'ms');
      return;
    }

    if (isVerbose() || forceLog) {
      console.info('[keepAlive] GET ' + url + ' -> ' + response.status + ' in ' + duration + 'ms');
    }
  } catch (error) {
    const duration = Date.now() - startedAt;
    const message = error.name === 'AbortError'
      ? 'timeout after ' + duration + 'ms'
      : error.message;
    console.warn('[keepAlive] GET ' + url + ' failed: ' + message);
  } finally {
    clearTimeout(timeout);
  }
}

function startKeepAlive() {
  if (!isEnabled()) {
    console.info('[keepAlive] Disabled (KEEP_ALIVE_ENABLED != true)');
    return;
  }

  if (!process.env.BASE_URL) {
    console.warn('[keepAlive] BASE_URL is not set. Keep-alive disabled.');
    return;
  }

  if (firstTimer || intervalTimer) {
    console.warn('[keepAlive] Already running');
    return;
  }

  console.info(
    '[keepAlive] Enabled. First ping in 60s, then every 10m. Verbose logs ' +
    (isVerbose() ? 'on.' : 'off.')
  );

  firstTimer = setTimeout(() => {
    firstTimer = null;
    pingHealth({ forceLog: true });
    intervalTimer = setInterval(() => {
      pingHealth();
    }, INTERVAL_MS);
  }, FIRST_DELAY_MS);
}

function stopKeepAlive() {
  if (firstTimer) {
    clearTimeout(firstTimer);
    firstTimer = null;
  }
  if (intervalTimer) {
    clearInterval(intervalTimer);
    intervalTimer = null;
  }
}

module.exports = { startKeepAlive, stopKeepAlive, pingHealth };
