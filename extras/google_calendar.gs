/**
 * Puente entre Echo y Google Calendar (Google Apps Script).
 *
 * Vive en tu cuenta de Google (script.google.com) y trabaja en tu calendario.
 * Echo le manda peticiones con una clave secreta; sin ella no hace nada.
 * Instalación: README de Echo, sección "Google Calendar".
 *
 * Necesita el servicio avanzado "Google Calendar API" (Servicios → +) y la
 * propiedad del script CLAVE (Configuración del proyecto → Propiedades del script),
 * con la misma clave que GOOGLE_SCRIPT_CLAVE en el .env de Echo.
 */

function doPost(e) {
  var peticion = JSON.parse(e.postData.contents);
  var clave = PropertiesService.getScriptProperties().getProperty('CLAVE');
  if (!clave || peticion.clave !== clave) {
    return responder({error: 'clave incorrecta'});
  }
  var calendario = peticion.calendario || 'primary';
  try {
    if (peticion.accion === 'listar') {
      return responder({items: listar(calendario, peticion.desde, peticion.hasta)});
    }
    if (peticion.accion === 'crear') {
      var creado = Calendar.Events.insert(peticion.evento, calendario);
      return responder({id: creado.id});
    }
    if (peticion.accion === 'borrar') {
      try {
        Calendar.Events.remove(calendario, peticion.id);
      } catch (error) {
        // Si ya no estaba (borrado desde el móvil), no es un error.
        if (!/not found|deleted|404|410/i.test(String(error))) throw error;
      }
      return responder({ok: true});
    }
    return responder({error: 'acción desconocida: ' + peticion.accion});
  } catch (error) {
    return responder({error: String(error)});
  }
}

/** Eventos entre dos momentos; los que se repiten, como días sueltos. */
function listar(calendario, desde, hasta) {
  var items = [];
  var pagina;
  do {
    var respuesta = Calendar.Events.list(calendario, {
      timeMin: desde,
      timeMax: hasta,
      singleEvents: true,
      orderBy: 'startTime',
      maxResults: 250,
      pageToken: pagina,
    });
    (respuesta.items || []).forEach(function (item) {
      // Solo lo que usa Echo: nombre, cuándo e identificador.
      items.push({id: item.id, summary: item.summary, start: item.start});
    });
    pagina = respuesta.nextPageToken;
  } while (pagina);
  return items;
}

function responder(datos) {
  return ContentService.createTextOutput(JSON.stringify(datos))
    .setMimeType(ContentService.MimeType.JSON);
}
