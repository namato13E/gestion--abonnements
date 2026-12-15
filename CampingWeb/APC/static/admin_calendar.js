document.addEventListener('DOMContentLoaded', async () => {
  const api = '/api/admin/calendar';
  const calendarEl = document.getElementById('calendar');
  const eventModal = document.getElementById('event-modal');
  const presetModal = document.getElementById('preset-modal');
  const deletePresetModal = document.getElementById('delete-preset-modal');
  const eventForm = document.getElementById('event-form');
  const clientSelect = document.getElementById('event-client');
  let calendar;
  let clients = [];
  let presets = [];

  const request = async (url, options = {}) => {
    const response = await fetch(url, {
      headers: {'Content-Type': 'application/json'},
      ...options
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error || 'Une erreur est survenue.');
    return data;
  };

  const showModal = modal => { modal.classList.add('visible'); modal.setAttribute('aria-hidden', 'false'); };
  const hideModal = modal => { modal.classList.remove('visible'); modal.setAttribute('aria-hidden', 'true'); };
  document.querySelectorAll('[data-close]').forEach(btn => btn.addEventListener('click', () => hideModal(document.getElementById(btn.dataset.close))));
  document.querySelectorAll('.calendar-modal').forEach(modal => modal.addEventListener('click', e => { if (e.target === modal) hideModal(modal); }));
  document.addEventListener('keydown', e => { if (e.key === 'Escape') document.querySelectorAll('.calendar-modal').forEach(hideModal); });

  function toInputDate(value) {
    const date = new Date(value);
    const local = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
    return local.toISOString().slice(0, 16);
  }

  function openEventModal(event = null, defaults = {}) {
    eventForm.reset();
    document.getElementById('event-id').value = event ? event.id : '';
    document.getElementById('event-title').value = event ? event.title : (defaults.title || '');
    document.getElementById('event-start').value = event ? toInputDate(event.start) : (defaults.start || '');
    document.getElementById('event-end').value = event && event.end ? toInputDate(event.end) : (defaults.end || '');
    document.getElementById('event-modal-title').textContent = event ? 'Modifier le rendez-vous' : 'Ajouter un rendez-vous';
    document.getElementById('delete-event-btn').hidden = !event;
    clientSelect.value = event && event.extendedProps.client_id ? String(event.extendedProps.client_id) : '';
    showModal(eventModal);
  }

  async function loadPresets() {
    presets = await request(`${api}/presets`);
    const list = document.getElementById('preset-list');
    const select = document.getElementById('preset-to-delete');
    list.replaceChildren();
    select.replaceChildren();
    if (!presets.length) list.innerHTML = '<p class="empty-presets">Aucun preset enregistré.</p>';
    presets.forEach(preset => {
      const item = document.createElement('button');
      item.type = 'button'; item.className = 'preset-item'; item.textContent = preset.title;
      item.addEventListener('click', () => {
        const start = new Date(); start.setMinutes(0, 0, 0); start.setHours(Math.max(9, start.getHours() + 1));
        const end = new Date(start.getTime() + 60 * 60000);
        openEventModal(null, {title: preset.title, start: toInputDate(start), end: toInputDate(end)});
      });
      list.appendChild(item);
      const option = document.createElement('option'); option.value = preset.title; option.textContent = preset.title; select.appendChild(option);
    });
  }

  try {
    const [clientData, events] = await Promise.all([request(`${api}/clients`), request(`${api}/events`)]);
    clients = clientData;
    clientSelect.replaceChildren(new Option('Sélectionner un client', ''));
    clients.forEach(client => clientSelect.add(new Option(client.name, client.id)));

    calendar = new FullCalendar.Calendar(calendarEl, {
      locale: 'fr', initialView: 'dayGridMonth', height: 'auto', nowIndicator: true,
      editable: true, eventStartEditable: true, eventDurationEditable: true,
      dayMaxEvents: true, slotMinTime: '09:00:00', slotMaxTime: '19:00:00',
      headerToolbar: {left: 'prev,next today', center: 'title', right: 'dayGridMonth,timeGridWeek,timeGridDay'},
      events,
      eventClick: info => openEventModal(info.event),
      eventDrop: async info => {
        try { await request(`${api}/events/${info.event.id}`, {method:'PUT', body: JSON.stringify({start: info.event.startStr, end: info.event.endStr || info.event.startStr})}); }
        catch (error) { info.revert(); alert(error.message); }
      },
      eventResize: async info => {
        try { await request(`${api}/events/${info.event.id}`, {method:'PUT', body: JSON.stringify({start: info.event.startStr, end: info.event.endStr})}); }
        catch (error) { info.revert(); alert(error.message); }
      },
      dateClick: info => {
        const start = new Date(info.date); if (info.allDay) start.setHours(9,0,0,0);
        const end = new Date(start.getTime() + 60*60000);
        openEventModal(null, {start: toInputDate(start), end: toInputDate(end)});
      }
    });
    calendar.render();
    await loadPresets();
  } catch (error) {
    calendarEl.innerHTML = `<p class="calendar-error">Impossible de charger le calendrier : ${error.message}</p>`;
  }

  document.getElementById('add-event-btn').addEventListener('click', () => openEventModal());
  eventForm.addEventListener('submit', async e => {
    e.preventDefault();
    const id = document.getElementById('event-id').value;
    const payload = {
      title: document.getElementById('event-title').value.trim(),
      start: document.getElementById('event-start').value,
      end: document.getElementById('event-end').value,
      client_id: clientSelect.value
    };
    try {
      await request(id ? `${api}/events/${id}` : `${api}/events`, {method: id ? 'PUT' : 'POST', body: JSON.stringify(payload)});
      hideModal(eventModal); calendar.refetchEvents();
    } catch (error) { alert(error.message); }
  });

  document.getElementById('delete-event-btn').addEventListener('click', async () => {
    const id = document.getElementById('event-id').value;
    if (!id || !confirm('Supprimer ce rendez-vous ?')) return;
    try { await request(`${api}/events/${id}`, {method:'DELETE'}); hideModal(eventModal); calendar.refetchEvents(); }
    catch (error) { alert(error.message); }
  });

  document.getElementById('add-preset-btn').addEventListener('click', () => showModal(presetModal));
  document.getElementById('preset-form').addEventListener('submit', async e => {
    e.preventDefault();
    try { await request(`${api}/presets`, {method:'POST', body: JSON.stringify({title: document.getElementById('preset-title').value.trim()})}); hideModal(presetModal); e.target.reset(); await loadPresets(); }
    catch (error) { alert(error.message); }
  });
  document.getElementById('delete-preset-btn').addEventListener('click', () => { if (presets.length) showModal(deletePresetModal); else alert('Aucun preset à supprimer.'); });
  document.getElementById('confirm-delete-preset').addEventListener('click', async () => {
    const title = document.getElementById('preset-to-delete').value;
    if (!title) return;
    try { await request(`${api}/presets/${encodeURIComponent(title)}`, {method:'DELETE'}); hideModal(deletePresetModal); await loadPresets(); }
    catch (error) { alert(error.message); }
  });
});
