// Paste into Code.gs in a private, standalone Google Apps Script project.
// Run setup once from the editor. It does not send email.
function setup() {
  const properties = PropertiesService.getScriptProperties();
  if (!properties.getProperty('APPS_SCRIPT_SECRET')) {
    properties.setProperty('APPS_SCRIPT_SECRET', Utilities.getUuid() + Utilities.getUuid());
  }
  console.log('Ready. Remaining recipients: ' + MailApp.getRemainingDailyQuota());
}

function result_(data) {
  return ContentService.createTextOutput(JSON.stringify(data))
    .setMimeType(ContentService.MimeType.JSON);
}

function doPost(e) {
  try {
    const properties = PropertiesService.getScriptProperties();
    const secret = properties.getProperty('APPS_SCRIPT_SECRET');
    const input = JSON.parse(e.postData.contents);
    if (!secret || typeof input.payload !== 'string' || typeof input.signature !== 'string') {
      return result_({error: 'auth'});
    }
    const expected = Utilities.base64Encode(
      Utilities.computeHmacSha256Signature(input.payload, secret, Utilities.Charset.UTF_8));
    let diff = expected.length ^ input.signature.length;
    for (let i = 0; i < expected.length; i++) {
      diff |= expected.charCodeAt(i) ^ input.signature.charCodeAt(i);
    }
    if (diff !== 0) return result_({error: 'auth'});
    const msg = JSON.parse(input.payload);
    const now = Date.now();
    if (!Number.isInteger(msg.time) || Math.abs(now - msg.time) > 300000) {
      return result_({error: 'expired'});
    }
    const remaining = MailApp.getRemainingDailyQuota();
    if (msg.action === 'check') return result_({ok: true, remaining: remaining});
    if (!remaining) return result_({error: 'quota'});
    const address = /^[^\s,;<>@]+@[^\s,;<>@]+$/;
    if (msg.action !== 'send' || !address.test(msg.to) || !/^[a-f0-9]{32}$/.test(msg.nonce)
        || /[\r\n]/.test(msg.subject) || (msg.replyTo && !address.test(msg.replyTo))) {
      return result_({error: 'invalid'});
    }
    // Remember only short-lived request identifiers. Do not store mail contents.
    const lock = LockService.getScriptLock();
    lock.waitLock(5000);
    try {
      const key = 'sent_' + msg.nonce;
      const saved = properties.getProperties();
      if (saved[key]) return result_({error: 'duplicate'});
      for (const id of Object.keys(saved)) {
        if (id.startsWith('sent_') && Number(saved[id]) < now) properties.deleteProperty(id);
      }
      properties.setProperty(key, String(msg.time + 300000));
    } finally {
      lock.releaseLock();
    }
    const mail = {to: msg.to, subject: msg.subject, body: msg.text,
                  htmlBody: msg.html, name: 'SupportPilot'};
    if (msg.replyTo) mail.replyTo = msg.replyTo;
    MailApp.sendEmail(mail);
    return result_({ok: true, sent: true});
  } catch (err) {
    return result_({error: 'script'});
  }
}
