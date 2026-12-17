
document.addEventListener('DOMContentLoaded', async () => {

  // Récupération du calendrier public
  const el = document.getElementById('public-calendar');

  // Vérifie si le client est connecté
  const loggedClient = el.dataset.client === 'true';
  console.log("Valeur data-client :", el.dataset.client);
  console.log("Client connecté :", loggedClient);

  // Fonction pour récupérer les activités depuis Flask
  const load = async () => {
    const r = await fetch('/api/animations');
    const d = await r.json();

    if (!r.ok) {
      throw new Error(d.error || 'Erreur de chargement');
    }
    return d;
  };

  try {
    // Création du calendrier FullCalendar
    const calendar = new FullCalendar.Calendar(el, {

      locale: 'fr',
      initialView: 'timeGridWeek',
      slotMinTime: '08:00:00',
      slotMaxTime: '23:00:00',
      allDaySlot: false,
      height: 'auto',
      expandRows: true,
      nowIndicator: true,
      dayMaxEvents: true,
      handleWindowResize: true,

      // Barre de navigation du calendrier
      headerToolbar: {
        left: 'prev,next today',
        center: 'title',
        right: 'timeGridWeek,listWeek'
      },

      // Chargement des activités
      //avant : events: await load(),
      events: async (fetchInfo, successCallback, failureCallback) => {
          try {
              const activities = await load();
              successCallback(activities);
          } catch (error) {
              failureCallback(error);
          }
      },

      // Personnalisation de chaque activité affichée
      eventDidMount(info) {
        const p = info.event.extendedProps;

        // Ajoute une classe si le client est déjà inscrit
        if (p.is_registered) {
          info.el.classList.add('activity-registered');
        }
      },

      // Action lorsqu'un client clique sur une activité
      eventClick: async info => {

        const p = info.event.extendedProps;

        // Date de l'activité
        const date = info.event.start.toLocaleString('fr-FR');

        // Vérifie si le client est déjà inscrit
        const already = !!p.is_registered;

        // Préparation des informations de l'activité
        const details =
          `${info.event.title}\n` +
          `${date}\n` +
          `Type : ${p.type || 'Activité'}\n` +
          `Animateur(s) : ${p.animateur || 'Non attribué'}\n` +
          `Inscrits : ${p.registered_count || 0}\n\n`;

        // Si le client n'est pas connecté, proposer la connexion
        if (!loggedClient) {

          if (
            confirm(
              details +
              'Pour t’inscrire, tu dois te connecter. Aller à la page de connexion ?'
            )
          ) {
            window.location.href = '/connexion';
          }

          return;
        }

        // Détermine l'action selon l'inscription actuelle
        const action = already
          ? 'te désinscrire'
          : 't’inscrire';

        // Demande confirmation au client
        if (!confirm(details + `Veux-tu ${action} ?`)) {
          return;
        }

        try {

          // Envoi de la demande d'inscription ou de désinscription à Flask
          const response = await fetch(
            `/api/animations/${info.event.id}/inscription`,
            {
              method: already ? 'DELETE' : 'POST'
            }
          );

          const result = await response.json();

          if (!response.ok) {
            throw new Error(result.error || 'Action impossible');
          }

          // Affiche le message de confirmation
          alert(result.message);

          // Actualise les activités et les inscriptions
          calendar.refetchEvents();

        } catch (e) {
          alert(e.message);
        }
      }
    });

    // Affichage du calendrier sur la page
    calendar.render();

  } catch (e) {

    // Message affiché si le calendrier ne peut pas être chargé
    el.textContent =
      `Impossible de charger le calendrier : ${e.message}`;
  }
});