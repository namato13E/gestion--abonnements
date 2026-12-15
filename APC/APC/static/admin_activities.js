
document.addEventListener('DOMContentLoaded', async () => {

    // ==========================================
    // 1. RÉCUPÉRATION DES ÉLÉMENTS HTML
    // ==========================================

    const el = document.getElementById('activity-calendar');
    const modal = document.getElementById('activity-modal');

    const clientsEl = document.getElementById('registered-clients');
    const animatorSelect = document.getElementById('activity-animator');

    const feedback = document.getElementById('activity-feedback');

    let selectedId = null;

    // ==========================================
    // 2. FONCTION API
    // ==========================================

    async function api(url, options = {}) {
        const r = await fetch(url, {
            headers: {
                'Content-Type': 'application/json'
            },
            ...options
        });

        const d = await r.json().catch(() => ({}));

        if (!r.ok) {
            throw new Error(d.error || 'Erreur serveur');
        }

        return d;
    }


    // ==========================================
    // 3. FERMETURE DE LA FENÊTRE MODALE
    // ==========================================

    function close() {
        modal.classList.remove('open');
        modal.setAttribute('aria-hidden', 'true');
    }

    document.getElementById('close-activity')
        .addEventListener('click', close);

    modal.addEventListener('click', e => {

        if (e.target === modal) {
            close();
        }
    });

    document.addEventListener('keydown', e => {

        if (e.key === 'Escape') {
            close();
        }
    });


    // ==========================================
    // 4. CHARGEMENT DES DONNÉES
    // ==========================================

    try {

        const [events, animators] = await Promise.all([

            api('/api/animations'),

            api('/api/admin/animateurs')

        ]);


        // ==========================================
        // 5. CHARGEMENT DES ANIMATEURS
        // ==========================================

        animatorSelect.replaceChildren(
            new Option('Aucun animateur', '')
        );

        animators.forEach(a => {

            animatorSelect.add(
                new Option(
                    `${a.Prenom} ${a.Nom}`,
                    a.IdAnim
                )
            );

        });


        // ==========================================
        // 6. INITIALISATION DU CALENDRIER
        // ==========================================

        const calendar = new FullCalendar.Calendar(el, {

            locale: 'fr',

            initialView: 'dayGridMonth',

            height: 'auto',

            nowIndicator: true,

            dayMaxEvents: true,

            headerToolbar: {
                left: 'prev,next today',
                center: 'title',
                right: 'dayGridMonth,timeGridWeek,listWeek'
            },

            events,


            // ==========================================
            // 7. CLIC SUR UNE ACTIVITÉ
            // ==========================================

            eventClick: async info => {
                selectedId = info.event.id;
                feedback.textContent = '';
                document.getElementById('activity-title')
                    .textContent = info.event.title;

                document.getElementById('activity-datetime')
                    .textContent = info.event.start.toLocaleString('fr-FR');

                // Affichage du chargement des inscrits

                clientsEl.innerHTML = '<li>Chargement...</li>';
                modal.classList.add('open');
                modal.setAttribute('aria-hidden', 'false');


                // ==========================================
                // 8. RÉCUPÉRATION DES DÉTAILS DE L'ACTIVITÉ
                // ==========================================

                try {
                    const d = await api(
                        `/api/admin/animations/${selectedId}`
                    );


                    // Liste des clients inscrits

                    clientsEl.replaceChildren();
                    if (!d.clients.length) {
                        const li = document.createElement('li');
                        li.textContent = 'Aucun client inscrit.';
                        clientsEl.appendChild(li);
                    }

                    d.clients.forEach(c => {

                        const li = document.createElement('li');

                        li.textContent = `${c.prenom} ${c.nom}${c.email ? ' — ' + c.email : ''}`;
                        clientsEl.appendChild(li);
                    });


                    // Sélection de l'animateur

                    animatorSelect.value = d.animator_ids.length
                        ? String(d.animator_ids[0])
                        : '';

                } catch (e) {

                    clientsEl.innerHTML = '';

                    const li = document.createElement('li');
                    li.textContent = e.message;
                    clientsEl.appendChild(li);
                }
            }
        });


        // Affichage du calendrier
        calendar.render();
    } catch (e) {

        el.textContent =
            `Impossible de charger le calendrier : ${e.message}`;
    }


    // ==========================================
    // 9. ENREGISTREMENT DE L'ANIMATEUR
    // ==========================================

    document.getElementById('save-animator')
        .addEventListener('click', async () => {

            if (!selectedId) {return;}
            if (!animatorSelect.value) {
                feedback.textContent =
                    'Sélectionne un animateur.';
                return;
            }
            try {
                const d = await api(
                    `/api/admin/animations/${selectedId}/animateur`,
                    {
                        method: 'PUT',

                        body: JSON.stringify({
                            animator_id: animatorSelect.value
                        })
                    }
                );

                feedback.textContent = d.message;
            } catch (e) {
                feedback.textContent = e.message;
            }
        });
});
