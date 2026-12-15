document.addEventListener('DOMContentLoaded', async () => {
  const el=document.getElementById('calendar'), modal=document.getElementById('event-modal');
  if(!el) return;
  const $=id=>document.getElementById(id);
  let calendar=null, animators=[], types=[];
  const api=async(url,options={})=>{const r=await fetch(url,{headers:{'Content-Type':'application/json'},...options});const d=await r.json().catch(()=>({}));if(!r.ok)throw new Error(d.error||'Erreur serveur');return d;};
  const show=()=>{modal.classList.add('visible');modal.setAttribute('aria-hidden','false');};
  const hide=()=>{modal.classList.remove('visible');modal.setAttribute('aria-hidden','true');};
  document.querySelectorAll('[data-close]').forEach(b=>b.addEventListener('click',hide));
  modal.addEventListener('click',e=>{if(e.target===modal)hide();});
  document.addEventListener('keydown',e=>{if(e.key==='Escape')hide();});
  const pad=n=>String(n).padStart(2,'0');
  const dateStr=d=>`${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}`;
  const timeStr=d=>`${pad(d.getHours())}:${pad(d.getMinutes())}`;
  function fillAnimatorChecks(selected=[]){
    const box=$('animator-checklist');box.replaceChildren();
    animators.forEach(a=>{const label=document.createElement('label');label.className='animator-option';const cb=document.createElement('input');cb.type='checkbox';cb.value=a.IdAnim;cb.checked=selected.map(String).includes(String(a.IdAnim));label.append(cb,document.createTextNode(`${a.Prenom} ${a.Nom}`));box.append(label);});
  }
  async function openActivity(event=null, date=null){
    $('event-form').reset();$('event-id').value=event?event.id:'';
    $('event-modal-title').textContent=event?'Modifier l’activité':'Ajouter une activité';
    $('delete-event-btn').hidden=!event;
    $('event-title').value=event?event.title:'';
    $('event-date').value=event?dateStr(event.start):dateStr(date||new Date());
    $('event-start').value=event?timeStr(event.start):'09:00';
    $('event-end').value=event&&event.end?timeStr(event.end):'10:00';
    $('event-type').value='';$('registered-clients').replaceChildren();$('registered-count').textContent=event?'Chargement des inscriptions…':'Enregistre l’activité pour consulter les inscriptions.';
    fillAnimatorChecks([]);
    if(event){
      try{const d=await api(`/api/admin/animations/${event.id}`);const a=d.activity;$('event-title').value=a.NomAnim;$('event-date').value=a.Date;$('event-start').value=String(a.HeureDebutAnim).slice(0,5);$('event-end').value=String(a.HeureFinAnim).slice(0,5);$('event-type').value=String(a.IdTypeAnim||'');fillAnimatorChecks(d.animator_ids);
        $('registered-count').textContent=`${d.clients.length} inscrit(s)`;
        if(!d.clients.length){const li=document.createElement('li');li.textContent='Aucun inscrit pour le moment.';$('registered-clients').append(li);}
        d.clients.forEach(c=>{const li=document.createElement('li');li.textContent=`${c.prenom} ${c.nom}${c.email?' — '+c.email:''}`;$('registered-clients').append(li);});
      }catch(e){$('registered-count').textContent=e.message;}
    }
    show();
  }
  try{
    [animators,types]=await Promise.all([api('/api/admin/animateurs'),api('/api/admin/types-activite')]);
    $('event-type').replaceChildren(new Option('Sélectionner un type',''));
    types.forEach(t=>$('event-type').add(new Option(t.LibelleTypeAnim,t.IdTypeAnim)));
    calendar=new FullCalendar.Calendar(el,{locale:'fr',initialView:'dayGridMonth',height:'auto',expandRows:true,nowIndicator:true,editable:true,eventStartEditable:true,eventDurationEditable:false,dayMaxEvents:true,handleWindowResize:true,
      headerToolbar:{left:'prev,next today',center:'title',right:'dayGridMonth,timeGridWeek,listWeek'},
      events:(info,success,failure)=>fetch('/api/animations').then(r=>r.json()).then(success).catch(failure),
      eventClick:info=>openActivity(info.event),
      dateClick:info=>openActivity(null,info.date),
      eventDrop:async info=>{try{const d=info.event.start;await api(`/api/admin/animations/${info.event.id}`,{method:'PUT',body:JSON.stringify({date:dateStr(d),start:timeStr(d),end:info.event.end?timeStr(info.event.end):timeStr(new Date(d.getTime()+3600000))})});calendar.refetchEvents();}catch(e){info.revert();alert(e.message);}},
      eventDidMount:info=>{const p=info.event.extendedProps;info.el.title=`${p.type||'Activité'} · ${p.animateur||'Non attribué'} · ${p.registered_count||0} inscrit(s)`;}
    });calendar.render();
  }catch(e){el.textContent=`Impossible de charger le calendrier : ${e.message}`;return;}
  $('add-event-btn').addEventListener('click',()=>openActivity());
  $('event-form').addEventListener('submit',async e=>{e.preventDefault();const id=$('event-id').value;const payload={title:$('event-title').value.trim(),type_id:$('event-type').value,date:$('event-date').value,start:$('event-start').value,end:$('event-end').value};
    try{let saved;if(id){saved=await api(`/api/admin/animations/${id}`,{method:'PUT',body:JSON.stringify(payload)});}else{saved=await api('/api/admin/animations',{method:'POST',body:JSON.stringify(payload)});}
      const activityId=id||saved.id;const animator_ids=[...document.querySelectorAll('#animator-checklist input:checked')].map(x=>Number(x.value));await api(`/api/admin/animations/${activityId}/animateurs`,{method:'PUT',body:JSON.stringify({animator_ids})});hide();calendar.refetchEvents();
    }catch(err){alert(err.message);}
  });
  $('delete-event-btn').addEventListener('click',async()=>{const id=$('event-id').value;if(!id||!confirm('Supprimer cette activité et toutes ses inscriptions ?'))return;try{await api(`/api/admin/animations/${id}`,{method:'DELETE'});hide();calendar.refetchEvents();}catch(e){alert(e.message);}});
});
