/**
 * Bridge between Echo and Google Calendar (Google Apps Script).
 *
 * It lives in your Google account (script.google.com) and works on your calendar.
 * Echo sends it requests with a secret key; without it, it does nothing.
 * Setup: Echo's README, "Google Calendar" section.
 *
 * It needs the advanced service "Google Calendar API" (Services → +) and the
 * script property CLAVE (Project Settings → Script Properties), with the same
 * key as GOOGLE_SCRIPT_KEY in Echo's .env.
 *
 * The request keys (clave, accion, calendario, listar, crear, borrar) are in
 * Spanish because the first version of Echo used them: changing them would
 * break the scripts that are already deployed.
 */

function doPost(e) {
  var request = JSON.parse(e.postData.contents);
  var key = PropertiesService.getScriptProperties().getProperty('CLAVE');
  if (!key || request.clave !== key) {
    return reply({error: 'wrong key'});
  }
  var calendar = request.calendario || 'primary';
  try {
    if (request.accion === 'listar') {
      return reply({items: list(calendar, request.desde, request.hasta)});
    }
    if (request.accion === 'crear') {
      var created = Calendar.Events.insert(request.evento, calendar);
      return reply({id: created.id});
    }
    if (request.accion === 'borrar') {
      try {
        Calendar.Events.remove(calendar, request.id);
      } catch (error) {
        // If it was already gone (deleted from the phone), it isn't an error.
        if (!/not found|deleted|404|410/i.test(String(error))) throw error;
      }
      return reply({ok: true});
    }
    return reply({error: 'unknown action: ' + request.accion});
  } catch (error) {
    return reply({error: String(error)});
  }
}

/** Events between two moments; repeating ones, as single days. */
function list(calendar, from, to) {
  var items = [];
  var page;
  do {
    var answer = Calendar.Events.list(calendar, {
      timeMin: from,
      timeMax: to,
      singleEvents: true,
      orderBy: 'startTime',
      maxResults: 250,
      pageToken: page,
    });
    (answer.items || []).forEach(function (item) {
      // Only what Echo uses: name, when and id.
      items.push({id: item.id, summary: item.summary, start: item.start});
    });
    page = answer.nextPageToken;
  } while (page);
  return items;
}

function reply(data) {
  return ContentService.createTextOutput(JSON.stringify(data))
    .setMimeType(ContentService.MimeType.JSON);
}
