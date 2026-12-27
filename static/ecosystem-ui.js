/* SCI Connect V3.3–V3.6 — additive connected ecosystem. */
(function(){'use strict';
 const ECO={};
 const x=v=>E(v??'');
 const query=()=>new URLSearchParams(location.search);
 const fmtDate=v=>{
  if(!v)return 'TBA';
  // The SCI event schedule is managed in Malaysia time, even if a user/browser
  // is elsewhere. Naive local ISO timestamps from legacy forms represent MYT.
  const str=String(v),bare=/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?$/.test(str);
  const when=new Date(bare?str+'+08:00':str.length===10?str+'T12:00:00+08:00':str);
  return isNaN(when)?str:when.toLocaleString('en-MY',{dateStyle:'medium',timeStyle:'short',timeZone:'Asia/Kuala_Lumpur'});
 };
 const dateKey=d=>`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
 const today=()=>dateKey(new Date());
 const shiftDate=(value,n,unit='day')=>{const d=new Date((value||today())+'T12:00:00');if(unit==='month')d.setMonth(d.getMonth()+n);else if(unit==='week')d.setDate(d.getDate()+7*n);else d.setDate(d.getDate()+n);return dateKey(d)};
 const shell=(title,subtitle,contents,admin=false,active='')=>appLayout(head(title,subtitle)+contents,active||location.pathname,admin);
 const publicTitle=(label,title,description)=>`<div class="eco-public-intro"><div class="container"><div class="eyebrow">SCI CONNECT / ${x(label)}</div><h1>${x(title)}</h1><p>${x(description)}</p></div></div>`;
 const hint=t=>`<p class="eco-muted">${x(t)}</p>`;
 const lnk=(href,label)=>`<a data-link href="${x(href)}" class="btn outline sm">${x(label)} ${I('arrow',14)}</a>`;
 const box=(title,content,cls='')=>`<section class="surface panel eco-panel ${cls}"><h2>${x(title)}</h2>${content}</section>`;
 const tag=v=>`<span class="eco-tag">${x(v||'Pending')}</span>`;
 const fmtNum=v=>Number(v||0).toLocaleString('en-MY');
 const clone=o=>JSON.parse(JSON.stringify(o));
 const cardsEvent=(list,staff=false)=>list.map(z=>`<a data-link href="${staff?'/admin/engagement/':'/upcoming/'}${z.id}" class="eco-event-card"><div class="eco-event-date">${fmtDate(z.start_at)}</div><h3>${x(z.title)}</h3><p>${x(z.category)} • ${x(z.venue||'Venue TBA')}</p><div class="eco-card-foot">${tag(z.status)}<span>${I('arrow',17)}</span></div></a>`).join('');
 ECO.handles=path=>path==='/calendar'||path==='/portal/calendar'||path==='/admin/calendar'||path==='/portal/tickets'||/^\/portal\/tickets\/\d+$/.test(path)||/^\/admin\/engagement\/\d+$/.test(path)||path==='/admin/engagement'||path==='/admin/content-studio'||path==='/admin/media-library'||path==='/admin/proposal-templates'||path==='/admin/intelligence'||/^\/upcoming\/\d+$/.test(path);
 ECO.page=async path=>{
  if(path==='/calendar'||path==='/portal/calendar'||path==='/admin/calendar')return calendarPage(path);
  if(/^\/upcoming\/\d+$/.test(path))return publicEventPage(Number(path.split('/').at(-1)));
  if(path==='/portal/tickets')return ticketsPage();
  if(/^\/portal\/tickets\/\d+$/.test(path))return ticketPage(Number(path.split('/').at(-1)));
  if(path==='/admin/engagement')return engagementIndex();
  if(path.startsWith('/admin/engagement/'))return engagementManager(Number(path.split('/').at(-1)));
  if(path==='/admin/content-studio')return contentStudio();
  if(path==='/admin/media-library')return mediaLibrary();
  if(path==='/admin/proposal-templates')return templateManager();
  if(path==='/admin/intelligence')return intelligence();
 };
 async function calendarPage(path){
  const admin=path.startsWith('/admin'),portal=path.startsWith('/portal');
  const view=['month','week','agenda'].includes(query().get('view'))?query().get('view'):'month';
  const anchor=query().get('anchor')||today();
  const route=path;
  const {from_date,until_exclusive,events}=await api(`/api/ecosystem/calendar?${new URLSearchParams({view,anchor,...(admin?{include_private:'true'}:{})})}`);
  const previous=shiftDate(anchor,-1,view==='agenda'?'month':view);
  const next=shiftDate(anchor,1,view==='agenda'?'month':view);
  let body='';
  if(view==='month'||view==='week'){
   const first=new Date(from_date+'T12:00:00'),last=new Date(until_exclusive+'T12:00:00');
   if(view==='month')first.setDate(first.getDate()-((first.getDay()+6)%7));
   let day=first;
   body='<div class="eco-weekheads">'+['Mon','Tue','Wed','Thu','Fri','Sat','Sun'].map(t=>`<b>${t}</b>`).join('')+'</div><div class="eco-calendar-grid">';
   for(let i=0;i<(view==='week'?7:42);i++){
    let k=dateKey(day);if(view==='month'&&i>=35&&day>=last)break;
    const subset=events.filter(e=>e.start_at.slice(0,10)<=k&&(e.end_at||e.start_at).slice(0,10)>=k);
    body+=`<div class="eco-day ${k===today()?'is-today':''} ${day.getMonth()!==new Date(anchor+'T12:00:00').getMonth()&&view==='month'?'outside':''}"><span class="eco-daynum">${day.getDate()}</span>${subset.slice(0,4).map(e=>`<a data-link href="${admin?'/admin/engagement/':'/upcoming/'}${e.id}" title="${x(e.title)}" class="eco-dayevent">${x(e.title)}</a>`).join('')}${subset.length>4?`<small>+${subset.length-4} more</small>`:''}</div>`;day.setDate(day.getDate()+1)
   }body+='</div>';
  }else body=`<div class="eco-agenda">${events.map(e=>`<div class="eco-agenda-item"><div class="eco-agenda-date">${fmtDate(e.start_at)}</div><div><h3>${x(e.title)}</h3><p>${x(e.venue)} • ${x(e.category)}</p></div>${lnk(admin?'/admin/engagement/'+e.id:'/upcoming/'+e.id,'Details')}</div>`).join('')||hint('No published events in this date range.')}</div>`;
  const controls=`<div class="eco-calendar-toolbar"><div class="eco-view-pills">${['month','week','agenda'].map(v=>`<a data-link href="${route}?view=${v}&anchor=${anchor}" class="${view===v?'chosen':''}">${v.toUpperCase()}</a>`).join('')}</div><div class="eco-calendar-arrows"><a data-link class="btn outline sm" href="${route}?view=${view}&anchor=${previous}" aria-label="Previous period">${I('arrowleft')}</a><strong>${new Date(anchor+'T12:00:00').toLocaleDateString('en-MY',{month:'long',year:'numeric'})}</strong><a data-link class="btn outline sm" href="${route}?view=${view}&anchor=${next}" aria-label="Next period">${I('arrow')}</a><a data-link class="btn outline sm" href="${route}?view=${view}&anchor=${today()}">Today</a></div></div>`;
  const content=`<div class="eco-calendar-surface">${controls}${body}</div><p class="eco-muted">${admin?'Staff view includes approved internal events.':'Only publicly published approved events appear here.'} Calendar entries do not reserve venues.</p>`;
  return admin?shell('SCI Event Calendar','Compare approved event schedules and spot potentially overlapping venue requests.',content,true,path):portal?shell('SCI Event Calendar','Explore upcoming approved SCI activities.',content,false,path):publicLayout(publicTitle('EVENT CALENDAR','What’s happening at SCI','Discover upcoming approved SCI programmes in month, week and agenda views.')+`<section class="section"><div class="container">${content}</div></section>`,'/calendar');
 }
 async function publicEventPage(id){
  const e=await api('/api/public/upcoming/'+id),c=await api('/api/ecosystem/engagement/'+id);
  let call='';if(c.registration_open){
   call=state.me?`<button class="btn primary" data-eco="register" data-id="${id}">${I('check')} Register for this event</button>`:`<a data-link class="btn primary" href="/sign-in?next=${encodeURIComponent('/upcoming/'+id)}">Sign in to register</a>`;
   if(c.seats_remaining!==null)call+=`<p class="eco-muted">${c.seats_remaining} seats remaining</p>`;
  }else call='<p class="eco-note">Registration is not currently open for this event.</p>';
  return publicLayout(publicTitle('APPROVED SCI PROGRAMME',e.title,'A scheduled SCI activity. Registration and attendance are separate from post-event verification.')+
   `<section class="section"><div class="container eco-public-event"><div class="surface panel"><div class="eco-feature-label">${tag('Approved upcoming')}</div><h2>Programme information</h2><div class="eco-kv"><span>Category</span><strong>${x(e.category)}</strong><span>Starting</span><strong>${fmtDate(e.start_at)}</strong><span>Ending</span><strong>${fmtDate(e.end_at)}</strong><span>Venue</span><strong>${x(e.venue)}</strong><span>Audience</span><strong>${x(e.community||'SCI community')}</strong><span>3ZERO club</span><strong>${x(e.club_name||'Not applicable')}</strong></div><h3>Agenda</h3><p>${x(e.agenda||'The organizer will share more details.')}</p></div><aside class="surface panel eco-registration-side"><span class="eyebrow">PARTICIPATE / SCI CONNECT</span><h2>Be part of the event.</h2><p>Register with an authorized SCI account to receive a private QR ticket. Attendance is recorded only after SCI staff check you in.</p>${call}${lnk('/calendar','Explore calendar')}</aside></div></section>`,'/calendar');
 }
 async function ticketsPage(){const list=await api('/api/ecosystem/my-tickets');return shell('My Event Tickets','Your registered events and private QR tickets.',
  `<div class="eco-event-list">${list.map(t=>`<a data-link href="/portal/tickets/${t.id}" class="eco-ticket-row"><div><span class="eyebrow">SCI EVENT / #${t.id}</span><h3>${x(t.title)}</h3><p>${fmtDate(t.start_at)} · ${x(t.venue)}</p></div><div>${tag(t.checked_in_at?'Checked in':t.status==='cancelled'?'Cancelled':t.event_status==='cancelled'?'Event cancelled':t.event_status==='postponed'?'Event postponed':'Registered')}${I('arrow')}</div></a>`).join('')||`<div class="surface panel"><h2>No tickets yet</h2><p>Find a published SCI event and register for a ticket.</p>${lnk('/calendar','Explore Event Calendar')}</div>`}</div>`,false,'/portal/tickets')}
 async function ticketPage(id){const t=await api('/api/ecosystem/tickets/'+id),eng=await api('/api/ecosystem/engagement/'+t.event_id);
  let certificate=t.checked_in_at&&eng.certificates_enabled?`<a href="${t.certificate_url}" class="btn outline" download>Participation acknowledgement (PDF)</a>`:'';
  let feedback=t.checked_in_at&&eng.feedback_open?`<form data-eco-form="feedback" data-id="${id}" class="eco-feedback-form"><label>How was this event? <select name="rating" required>${[5,4,3,2,1].map(i=>`<option value="${i}">${i} / 5</option>`).join('')}</select></label><label>Optional feedback <textarea name="comment" maxlength="1200" placeholder="What worked well? What could improve?"></textarea></label><button class="btn primary">Send feedback</button></form>`:hint('Feedback becomes available after you check in, if the organizer enables it.');
  return shell('Your SCI Event Ticket','Keep this code private and show it to the authorized SCI check-in team.',
  `<div class="eco-ticket-layout"><div class="surface panel eco-ticket-center"><span class="eyebrow">SCI CONNECT / SECURE QR TICKET</span><h2>${x(t.title)}</h2><p>${fmtDate(t.start_at)} · ${x(t.venue)}</p><img class="eco-qr" src="${t.qr_url}" alt="QR ticket for ${x(t.title)}"><div class="eco-ticket-code" id="ticket-code">${x(t.ticket_code)}</div><button type="button" class="btn outline sm" data-eco="copy-ticket" data-code="${x(t.ticket_code)}">Copy ticket code</button>${tag(t.checked_in_at?'Checked in':t.status==='cancelled'?'Registration cancelled':t.event_status==='cancelled'?'Event cancelled':t.event_status==='postponed'?'Event postponed':'Registration confirmed')}<p class="eco-muted">Your QR encodes a signed, event-specific code; it is not a payment or a general campus ID.</p></div><div class="surface panel"><h2>Event participation</h2>${t.checked_in_at?`<p class="eco-note">SCI check-in recorded at ${fmtDate(t.checked_in_at)}</p>`:hint('Bring this QR code to the event. Only authorized SCI staff can mark attendance.')}${certificate}${!t.checked_in_at&&t.status==='registered'&&['approved_upcoming','scheduled','postponed'].includes(t.event_status)?`<button type="button" class="btn outline" data-eco="cancel-ticket" data-id="${id}">Cancel my registration</button>`:''}${t.checked_in_at&&t.event_status!=='cancelled'?`<h3>Did you volunteer?</h3><form data-campus-form="volunteer" data-id="${t.event_id}" class="eco-feedback-form"><label>Minutes volunteered <input type="number" name="minutes" min="1" max="1440" required></label><label>Work performed <input name="note" maxlength="700" placeholder="Describe what you did"></label><button class="btn outline">Submit volunteer hours</button></form>`:''}<h3>Share feedback</h3>${feedback}${lnk('/portal/tickets','Back to tickets')}</div></div>`,false,'/portal/tickets');
 }
 async function engagementIndex(){const events=await api('/api/events?scope=all');return shell('Event Registration & Attendance','Manage participant registration, QR scanning, feedback and optional certificates.',
  `<div class="eco-event-list">${events.map(e=>`<a data-link class="eco-ticket-row" href="/admin/engagement/${e.id}"><div><span class="eyebrow">${x(e.proposal.ref)}</span><h3>${x(e.proposal.title)}</h3><p>${fmtDate(e.proposal.start_at)} · ${x(e.proposal.venue)}</p></div>${I('arrow')}</a>`).join('')||hint('Approved SCI events will appear here.')}</div>`,true,'/admin/engagement')}
 async function engagementManager(eid){const [e,regs,feedback]=await Promise.all([api('/api/events/'+eid),api('/api/ecosystem/events/'+eid+'/registrations'),api('/api/ecosystem/events/'+eid+'/feedback-summary')]);
  const cfg=await api('/api/ecosystem/engagement/'+eid).catch(()=>null);
  let rows=regs.map(r=>`<tr><td>${x(r.name)}<small class="cell-sub">${x(r.email)}</small></td><td>${x(r.registered_at?.slice(0,16))}</td><td>${tag(r.checked_in_at?'Checked in':r.status==='cancelled'?'Cancelled':'Registered')}</td><td><button type="button" class="btn outline sm" data-eco="fill-checkin" data-code="${x(r.ticket_code)}">Use ticket</button></td></tr>`).join('');
  const controls=`<div class="eco-engagement-grid">${box('Registration configuration',`<form data-eco-form="engagement" data-id="${eid}"><label class="eco-check"><input type="checkbox" name="registration_open" ${cfg?.registration_open?'checked':''}> Open registration</label><label class="eco-field">Maximum registrations (0 = unlimited)<input name="capacity" type="number" min="0" max="100000" value="${cfg?.capacity||0}" required></label><label class="eco-check"><input type="checkbox" name="feedback_open" ${cfg?.feedback_open?'checked':''}> Accept participant feedback</label><label class="eco-check"><input type="checkbox" name="certificates_enabled" ${cfg?.certificates_enabled?'checked':''}> Allow downloadable participation acknowledgements</label><button type="submit" class="btn primary">Save event engagement settings</button><p class="eco-muted">Attendance acknowledgements are not official academic credentials.</p></form>`)}${box('Scan or enter a signed QR ticket',`<form data-eco-form="checkin"><label class="eco-field">Ticket code<input name="ticket_code" id="eco-checkin-code" placeholder="SCI-…" required></label><div class="flex"><button class="btn primary">Confirm attendance</button><button type="button" class="btn outline" data-eco="camera-start">Use camera</button></div></form><div class="eco-camera-wrap" hidden><video id="eco-scanner-video" playsinline autoplay muted></video><button data-eco="camera-stop" class="btn outline sm">Stop camera</button></div><div id="eco-checkin-result" role="status" aria-live="polite"></div><p class="eco-muted">Camera scanning requires a compatible browser and permission. Manual code entry always works.</p>`)}</div>`;
  return shell('Attendance · '+e.proposal.title,'One connected event record for registrations, check-ins, feedback and reporting.',
   `<div class="eco-summary-grid"><div class="eco-kpi"><strong>${regs.filter(r=>r.status==='registered').length}</strong><span>Registered</span></div><div class="eco-kpi"><strong>${regs.filter(r=>r.checked_in_at).length}</strong><span>Checked in</span></div><div class="eco-kpi"><strong>${feedback.count}</strong><span>Feedback responses</span></div><div class="eco-kpi"><strong>${feedback.average_rating??'—'}</strong><span>Average rating / 5</span></div></div>${controls}${box('Participant roster',`<div class="table-wrap"><table class="data-table"><thead><tr><th>Participant</th><th>Registered</th><th>Attendance</th><th>Action</th></tr></thead><tbody>${rows||'<tr><td colspan="4">No registrations yet</td></tr>'}</tbody></table></div>`)}<p class="eco-muted">Personal participant details are available only to authorized SCI staff.</p>`,true,'/admin/engagement');
 }
 async function templateManager(){const list=await api('/api/ecosystem/templates');return shell('Smart Proposal Templates','Admin-managed starting points reduce repetitive entry, without bypassing submission validation.',
  `<div class="eco-two-column">${box('Available templates',list.map(t=>`<div class="eco-list-tile"><div><h3>${x(t.name)}</h3><p>${x(t.description||t.category)} · ${Object.keys(t.fields||{}).length} prefilled fields</p></div><div>${tag(t.enabled?'Enabled':'Disabled')}<button class="btn outline sm" type="button" data-eco="template-toggle" data-id="${t.id}" data-enabled="${t.enabled}">${t.enabled?'Disable':'Enable'}</button></div></div>`).join('')||hint('No proposal templates created yet.'))}${box('Create a template',`<form data-eco-form="template"><label class="eco-field">Template name<input name="name" required placeholder="Student-led workshop" maxlength="160"></label><label class="eco-field">Description<input name="description" maxlength="800"></label><label class="eco-field">Category<select name="category"><option>Academic Workshop</option><option>Research Activity</option><option>SCI Committee Activity</option><option>Community Engagement</option><option>3ZERO Club Activity</option></select></label><label class="eco-field">Default rationale<textarea name="rationale" maxlength="3000" placeholder="Describe the purpose and expected audience"></textarea></label><label class="eco-field">Default objectives<textarea name="objectives" maxlength="3000"></textarea></label><label class="eco-field">Default agenda<textarea name="agenda" maxlength="3000"></textarea></label><button class="btn primary" type="submit">Create template</button></form><p class="eco-muted">Applicants may edit prefilled values. Submission and approval checks still apply.</p>`)}</div>`,true,'/admin/proposal-templates')}
 async function contentStudio(){const rows=await api('/api/ecosystem/content');const media=await api('/api/ecosystem/media');
  const fieldLabels={hero_title:'Hero headline',hero_subtitle:'Hero description',hero_eyebrow:'Intro eyebrow',announcement:'Top announcement strip',activity_heading:'Activity journal heading',section_message:'Editorial supporting copy',hero_media_id:'Hero background image',hero_media_position:'Hero image focal point'};
  let editable=rows.map(v=>`<button type="button" class="eco-content-field" data-eco="studio-select" data-key="${x(v.key)}" aria-label="Edit ${x(fieldLabels[v.key])}"><div><strong>${x(fieldLabels[v.key])}</strong><p>${x((v.draft||'No content yet').slice(0,82))}</p></div>${v.draft!==v.published?tag('Unpublished changes'):I('edit',17)}</button>`).join('');
  return shell('SCI Content Studio','Click an area in the actual website preview to edit its content, save drafts or publish changes.',
   `<div class="eco-studio-layout"><aside class="surface panel eco-studio-sidebar"><h2>Editable regions</h2><div id="eco-content-pick">${editable}</div><div class="eco-editor-fields"><h3 id="eco-editor-title">Select an editable area</h3><form id="eco-content-form" data-eco-form="content" hidden><input type="hidden" name="key" id="eco-editor-key"><input type="hidden" name="version" id="eco-editor-version"><label class="eco-field" id="eco-editor-text-wrap">Content<textarea id="eco-editor-value" name="value" rows="5" maxlength="2000"></textarea></label><label class="eco-field" id="eco-editor-media-wrap" hidden>Choose a published image<select id="eco-editor-media" name="media_value"><option value="">No hero image</option>${media.filter(m=>m.published).map(m=>`<option value="${m.id}">${x(m.filename)}</option>`).join('')}</select></label><div id="eco-editor-position-wrap" hidden><p class="eco-muted">Adjust where the image appears inside the hero without cropping the original file.</p><label class="eco-field">Horizontal focus <input id="eco-image-x" type="range" min="0" max="100" step="1" value="50"></label><label class="eco-field">Vertical focus <input id="eco-image-y" type="range" min="0" max="100" step="1" value="50"></label><output id="eco-position-value">50% 50%</output></div><div class="eco-editor-actions"><button type="submit" class="btn outline" name="intent" value="save">Save draft</button><button type="submit" class="btn primary" name="intent" value="publish">Publish to website</button></div><p class="eco-muted">Publishing changes the public website immediately. The original SCI 3D logo is never replaced.</p></form></div>${lnk('/admin/media-library','Open Media Library')}</aside><div class="eco-studio-preview-wrap"><div class="eco-preview-toolbar"><span class="eyebrow">LIVE SCI WEBSITE PREVIEW</span><div class="flex"><button data-eco="studio-desktop" class="btn outline sm">Desktop</button><button data-eco="studio-mobile" class="btn outline sm">Mobile</button></div></div><iframe id="eco-site-preview" src="/?studio=preview" title="SCI Connect live editable website preview" loading="lazy"></iframe><p class="eco-muted">Click the homepage headline, text or featured area inside the preview. Links are disabled while editing.</p></div></div>`,true,'/admin/content-studio');
 }
 async function mediaLibrary(){const media=await api('/api/ecosystem/media');return shell('SCI Media Library','Upload verified SCI imagery, control public visibility, and reuse photos in the visual content editor.',
  `<div class="eco-two-column">${box('Upload a campus image',`<form data-eco-form="media" enctype="multipart/form-data"><label class="eco-field">Image (PNG, JPG, WebP, up to 6 MB)<input name="file" type="file" accept="image/png,image/jpeg,image/webp" required></label><button class="btn primary">Upload image</button></form><p class="eco-muted">Images remain private until an authorized administrator publishes them. Do not upload student photographs without suitable permission.</p>`)}${box('Image visibility','<p>Unpublished images are visible to administrators only. Published images may appear on the public site.</p>')}</div><div class="eco-media-grid">${media.map(m=>`<div class="eco-media-card"><div class="eco-media-thumb"><img src="${m.url}" alt="${x(m.alt)}" loading="lazy"></div><div class="eco-media-info"><h3>${x(m.filename)}</h3><p>${tag(m.published?'Published':'Private draft')}</p><form data-eco-form="media-edit" data-id="${m.id}"><label class="eco-field">Alt text<input name="alt" value="${x(m.alt)}" required maxlength="240"></label><label class="eco-check"><input name="published" type="checkbox" ${m.published?'checked':''}> Publicly available</label><button class="btn outline sm">Save image settings</button></form></div></div>`).join('')||hint('Upload a verified SCI photo to start building your image library.')}</div>`,true,'/admin/media-library')}
 async function intelligence(){const year=query().get('year')||'',d=await api('/api/ecosystem/analytics?year='+encodeURIComponent(year)),v=d.totals;
  const metrics=[['Event proposals',v.proposals],['Approved proposals',v.approved_proposals],['Upcoming activities',v.approved_upcoming],['Verified completed events',v.verified_completed],['Registered participants',v.registrations],['Confirmed check-ins',v.checked_in],['Verified beneficiaries',v.actual_beneficiaries],['Actual funding (RM)',Number(v.actual_external_fund_rm+v.actual_own_fund_rm).toFixed(2)]];
  const months=d.proposal_months,max=Math.max(...months.map(x=>x.count),1);
  return shell('SCI Intelligence & Verified Insights','Rule-based proposal quality guidance, event engagement metrics and linked verified reporting.',
   `<form data-filter class="eco-year-filter"><label>Academic year <input name="year" placeholder="2026/2027" value="${x(year)}"></label><button class="btn primary">Apply filter</button></form><div class="eco-summary-grid">${metrics.map(([label,n])=>`<div class="eco-kpi"><strong>${x(typeof n==='number'?fmtNum(n):n)}</strong><span>${x(label)}</span></div>`).join('')}</div><div class="eco-two-column">${box('Proposal activity by month',months.length?`<div class="eco-chart" role="img" aria-label="Bar chart showing submitted proposal records per month">${months.map(m=>`<div class="eco-chart-row"><span>${x(m.month)}</span><div class="eco-chart-track"><i data-style="--value:${100*m.count/max}%"></i></div><strong>${m.count}</strong></div>`).join('')}</div>`:hint('No proposals in the selected academic year.'))}${box('Proposal decision distribution',Object.entries(d.proposal_statuses).map(([k,n])=>`<div class="eco-insight-row"><span>${tag(k.replaceAll('_',' '))}</span><b>${n}</b></div>`).join('')||hint('No proposals found.'))}</div><div class="eco-two-column">${box('SCI operational insights',`<div class="eco-insights">${d.insights.map(t=>`<div class="eco-insight"><span>${I('spark')}</span><p>${x(t)}</p></div>`).join('')}</div><p class="eco-muted">${x(d.explanation)}</p>`)}${box('Source traceability',`<p>Review the original authorized records for each measure.</p><div class="eco-source-links">${Object.entries(d.source_links).map(([k,route])=>lnk(route,k.replaceAll('_',' '))).join('')}</div><p class="eco-muted">No AI model is making acceptance or rejection decisions. All impact totals use verified records only; planned values remain separate.</p>`)}</div><div class="surface panel"><h2>Engagement performance</h2><div class="eco-summary-grid"><div class="eco-kpi"><strong>${v.feedback_responses}</strong><span>Feedback responses</span></div><div class="eco-kpi"><strong>${v.average_feedback??'—'}</strong><span>Average rating / 5</span></div><div class="eco-kpi"><strong>${v.median_review_hours??'—'}</strong><span>Median proposal review hours</span></div></div><p class="eco-muted">The dataset reflects the selected academic year and actual saved state. Review duration is calculated only when both timestamps are present.</p></div>`,true,'/admin/intelligence');
 }

 const studioKeys={hero_title:['#hero-title','Hero headline'],hero_subtitle:['.cinema-intro>p','Hero supporting text'],hero_eyebrow:['.cinema-overline','Hero eyebrow'],announcement:['.cinema-hero','Announcement'],activity_heading:['.editorial-heading h2','Activity journal'],section_message:['.editorial-heading p','Editorial copy']};
 async function publishHomeContent(){
  if(location.pathname!=='/')return;
  let data;try{data=await api('/api/ecosystem/content/public')}catch{return}
  if(location.pathname!=='/')return;
  let h=document.querySelector('#hero-title');if(h&&data.hero_title){const raw=data.hero_title;const split=raw.indexOf('.');if(split>0&&split<raw.length-3){h.replaceChildren(document.createTextNode(raw.slice(0,split+1)),document.createElement('br'));const em=document.createElement('em');em.textContent=raw.slice(split+1).trim();h.append(em)}else h.textContent=raw}
  for(let [key,selector] of [['hero_subtitle','.cinema-intro>p'],['hero_eyebrow','.cinema-overline'],['activity_heading','.editorial-heading h2'],['section_message','.editorial-heading p']]){
   const node=document.querySelector(selector);if(node&&data[key])node.textContent=data[key];
  }
  document.querySelector('.eco-announcement')?.remove();
  if(data.announcement){const banner=document.createElement('div');banner.className='eco-announcement';banner.textContent=data.announcement;document.querySelector('.public-header')?.insertAdjacentElement('afterend',banner)}
  document.querySelector('.eco-custom-hero-img')?.remove();
  if(data.hero_media_id){const backdrop=document.querySelector('.cinema-stage-backdrop');if(backdrop){let img=document.createElement('img');img.src='/api/ecosystem/media/'+encodeURIComponent(data.hero_media_id);img.alt='SCI campus featured image';img.className='eco-custom-hero-img';img.style.objectPosition=data.hero_media_position||'50% 50%';backdrop.append(img)}}
 }

 function addProposalTools(){
  const f=document.querySelector('[data-proposal-form]');if(!f||document.querySelector('#eco-proposal-tools'))return;
  let tools=document.createElement('section');tools.id='eco-proposal-tools';tools.className='eco-form-tools surface';tools.innerHTML=`<div><span class="eyebrow">SCI / SMART PLANNING ASSISTANCE</span><h3>Start from a template or check your readiness</h3></div><div class="flex"><select id="eco-template-picker" aria-label="Select proposal template"><option value="">Blank proposal</option></select><button type="button" class="btn outline sm" data-eco="template-apply">Apply template</button><button type="button" class="btn outline sm" data-eco="readiness">Check readiness</button><button type="button" class="btn outline sm" data-eco="conflicts">Check venue dates</button></div><div id="eco-readiness-result" role="status" aria-live="polite"></div><div id="eco-conflict-result" role="status" aria-live="polite"></div>`;
  f.parentElement.insertBefore(tools,f);
  api('/api/ecosystem/templates').then(list=>{const sel=tools.querySelector('#eco-template-picker');for(let t of list.filter(x=>x.enabled)){let option=document.createElement('option');option.value=t.id;option.textContent=t.name;option.dataset.fields=JSON.stringify(t.fields);sel.append(option)}}).catch(()=>{});
  // Keep the cost and available funding summaries up to date even as rows are added/removed.
  const rows=f.querySelector('#proposal-budget-rows'),region=f.querySelector('.proposal-budget');
  if(rows&&region){
   const summary=document.createElement('div');summary.className='eco-budget-summary';
   summary.setAttribute('role','status');summary.setAttribute('aria-live','polite');
   rows.insertAdjacentElement('afterend',summary);
   const total=()=>{
    const number=v=>{const n=Number(v);return Number.isFinite(n)&&n>=0?n:0};
    const items=[...rows.querySelectorAll('.budget-row')];
    const cost=items.reduce((sum,row)=>sum+number(row.querySelector('[name=budget_qty]')?.value)*number(row.querySelector('[name=budget_unit]')?.value),0);
    const external=number(f.elements.estimated_external_fund?.value),own=number(f.elements.estimated_own_fund?.value);
    const funds=external+own,margin=funds-cost;
    summary.replaceChildren();
    const label=document.createElement('strong');label.textContent='Itemized estimated cost: RM '+cost.toLocaleString('en-MY',{minimumFractionDigits:2,maximumFractionDigits:2});
    const funded=document.createElement('span');funded.textContent='Projected funding: RM '+funds.toLocaleString('en-MY',{minimumFractionDigits:2,maximumFractionDigits:2});
    const balance=document.createElement('span');balance.textContent=(margin<0?'Potential funding gap: RM ':'Estimated available balance: RM ')+Math.abs(margin).toLocaleString('en-MY',{minimumFractionDigits:2,maximumFractionDigits:2});
    balance.className=margin<0?'eco-budget-warning':'eco-budget-balance';
    const note=document.createElement('small');note.textContent='Planning guidance only. Final expense and funding figures are verified after the event.';
    summary.append(label,funded,balance,note);
   };
   f.addEventListener('input',total);f.addEventListener('change',total);
   new MutationObserver(total).observe(rows,{childList:true});total();
  }
 }
 async function addApprovalStepper(){
  const path=location.pathname;
  const owned=/^\/portal\/proposals\/\d+$/.test(path);
  const admin=/^\/admin\/proposals\/\d+\/review$/.test(path);
  if(!owned&&!admin)return;
  const pid=Number(path.split('/')[3]);
  try{
   const proposal=await api('/api/proposals/'+pid);if(location.pathname!==path)return;
   const stages=['Draft','Submitted','SCI Review','Approved Event','Verified Impact'];
   const rank=proposal.report_status==='verified'?5:proposal.status==='approved'?4:['submitted','resubmitted','changes_requested','in_review'].includes(proposal.status)?3:1;
   const current=proposal.status==='changes_requested'?2:Math.min(rank-1,4);
   const stepper=document.createElement('div');stepper.className='eco-approval-stepper';
   const intro=document.createElement('div');intro.innerHTML='<span class="eyebrow">YOUR SCI EVENT / LIVE APPROVAL JOURNEY</span><h2>From proposal to verified impact</h2>';
   stepper.append(intro);
   const bar=document.createElement('ol');bar.className='eco-stepper-track';
   stages.forEach((name,i)=>{let item=document.createElement('li');item.className=i<rank?'eco-step-done':i===current?'eco-step-active':'';
     let dot=document.createElement('span');dot.className='eco-step-dot';dot.textContent=String(i+1).padStart(2,'0');
     let caption=document.createElement('strong');caption.textContent=name;item.append(dot,caption);bar.append(item)});
   stepper.append(bar);
   if(proposal.status==='changes_requested'){let help=document.createElement('p');help.className='eco-note';help.textContent='SCI requested changes. Read the reviewer’s comments, update your proposal and resubmit.';stepper.append(help)}
   const target=document.querySelector('.proposal-detail-grid');if(target)target.insertAdjacentElement('beforebegin',stepper);
  }catch(e){console.warn('Approval stepper unavailable',e)}
 }
 async function addProposalInsights(){if(!/^\/portal\/proposals\/\d+$/.test(location.pathname))return;
  let pid=location.pathname.split('/').at(-1),container=document.querySelector('.proposal-timeline');if(!container)return;
  try{const d=await api('/api/ecosystem/readiness/'+pid);if(location.pathname.split('/').at(-1)!==pid)return;
  let pane=document.createElement('div');pane.className='eco-readiness';pane.innerHTML=`<h3>Proposal readiness · ${d.score}%</h3><div class="eco-progress"><i data-style="width:${d.score}%"></i></div>${d.missing.length?`<p>Missing fields: ${x(d.missing.join(', '))}</p>`:'<p>Core submission fields are complete.</p>'}${d.suggestions.slice(0,4).map(t=>`<p class="eco-readiness-tip">${x(t)}</p>`).join('')}<p class="eco-muted">${x(d.disclaimer)}</p>`;container.append(pane);
  }catch{}
 }
 let studioData=[];
 async function studioMount(){
  const frame=document.querySelector('#eco-site-preview');if(!frame)return;
  try{studioData=await api('/api/ecosystem/content')}catch{return}
  const pick=key=>{
   const row=studioData.find(v=>v.key===key);if(!row)return;
   document.querySelectorAll('.eco-content-field').forEach(b=>b.classList.toggle('selected',b.dataset.key===key));
   document.querySelector('#eco-editor-title').textContent=key.replaceAll('_',' ');
   const f=document.querySelector('#eco-content-form');f.hidden=false;f.querySelector('#eco-editor-key').value=key;f.querySelector('#eco-editor-version').value=row.version;
   const value=f.querySelector('#eco-editor-value'),media=f.querySelector('#eco-editor-media');
   const mediaField=key==='hero_media_id',positionField=key==='hero_media_position';
   f.querySelector('#eco-editor-text-wrap').hidden=mediaField||positionField;
   f.querySelector('#eco-editor-media-wrap').hidden=!mediaField;
   f.querySelector('#eco-editor-position-wrap').hidden=!positionField;
   if(mediaField)media.value=row.draft;
   else if(positionField){const [x,y]=String(row.draft||'50% 50%').split(' ').map(v=>parseInt(v)||0);f.querySelector('#eco-image-x').value=x;f.querySelector('#eco-image-y').value=y;f.querySelector('#eco-position-value').textContent=`${x}% ${y}%`}
   else value.value=row.draft;
   f.scrollIntoView({behavior:'smooth',block:'nearest'});
  };
  window._sciStudioPick=pick;
  const wireFrame=()=>{
   try{
    const doc=frame.contentDocument;if(!doc)return;
    for(let [key,[selector]] of Object.entries(studioKeys)){
     let el=doc.querySelector(selector);if(!el)continue;el.dataset.studioKey=key;el.classList.add('eco-click-edit');el.setAttribute('title','Click to edit this SCI content');
    }
    if(doc.documentElement.dataset.sciStudioWired)return;
    doc.documentElement.dataset.sciStudioWired='true';
    doc.addEventListener('click',event=>{
     const t=event.target.closest('[data-studio-key],a');
     if(!t)return;
     event.preventDefault();event.stopImmediatePropagation();
     if(t.matches('[data-studio-key]'))pick(t.dataset.studioKey);
     else pick('hero_title');
    },true);
   }catch(e){console.warn('Live editor preview limited:',e)}
  };
  frame.addEventListener('load',wireFrame);
  try{if(frame.contentDocument?.readyState==='complete')wireFrame()}catch{}
  const positionHandler=()=>{
   const f=document.querySelector('#eco-content-form'),key=f?.querySelector('#eco-editor-key')?.value;
   if(key!=='hero_media_position')return;
   const v=`${f.querySelector('#eco-image-x').value}% ${f.querySelector('#eco-image-y').value}%`;
   f.querySelector('#eco-position-value').textContent=v;
   try{const hero=frame.contentDocument?.querySelector('.eco-custom-hero-img');if(hero)hero.style.objectPosition=v}catch{}
  };
  document.querySelector('#eco-image-x')?.addEventListener('input',positionHandler);
  document.querySelector('#eco-image-y')?.addEventListener('input',positionHandler);
  const editor=document.querySelector('#eco-editor-value');
  editor?.addEventListener('input',()=>{
   const key=document.querySelector('#eco-editor-key')?.value;const target=studioKeys[key]?.[0];
   try{const el=frame.contentDocument?.querySelector(target);if(el)el.textContent=editor.value}catch{}
  });
 }
 function siteMotion(){
  if(window.matchMedia?.('(prefers-reduced-motion: reduce)').matches)return;
  const cards=document.querySelectorAll('.activity-card,.eco-event-card');cards.forEach(el=>{
   el.onpointermove=event=>{if(event.pointerType==='touch')return;const r=el.getBoundingClientRect();const vx=(event.clientX-r.left)/r.width-.5,vy=(event.clientY-r.top)/r.height-.5;el.style.setProperty('--tiltx',(-vy*2.3)+'deg');el.style.setProperty('--tilty',(vx*2.3)+'deg')};
   el.onpointerleave=()=>{el.style.setProperty('--tiltx','0deg');el.style.setProperty('--tilty','0deg')};
  });
 }
 ECO.afterRender=async path=>{
  if(path==='/')publishHomeContent();
  if(path.startsWith('/portal/proposals/')){addProposalTools();addProposalInsights()}
  if(/^\/portal\/proposals\/\d+$/.test(path)||/^\/admin\/proposals\/\d+\/review$/.test(path))addApprovalStepper();
  if(path==='/admin/content-studio')studioMount();
  if(/^\/admin\/events\/\d+$/.test(path)){
   const id=path.split('/').at(-1),target=document.querySelector('.app-heading .actions')||document.querySelector('.app-heading');if(target&&!target.querySelector('.eco-engagement-shortcut'))target.insertAdjacentHTML('beforeend',`<a class="btn outline sm eco-engagement-shortcut" data-link href="/admin/engagement/${id}">Registration & QR attendance</a>`);
  }
  siteMotion();
 };
 let activeCamera=null,scanTimer=0;
 function stopCamera(){if(scanTimer){clearTimeout(scanTimer);scanTimer=0}if(activeCamera){activeCamera.getTracks().forEach(t=>t.stop());activeCamera=null}}
 ECO.beforeRender=()=>stopCamera();
 const saved=message=>{
  toast(message);window.SCI_BOT?.react?.('success');
  if(!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches){
   let e=document.createElement('div');e.className='eco-success-flecks';e.setAttribute('aria-hidden','true');e.innerHTML=Array.from({length:9},(_,i)=>`<i data-style="--n:${i}"></i>`).join('');document.body.append(e);setTimeout(()=>e.remove(),1000)
  }
 };
 async function ecoClick(btn){const type=btn.dataset.eco,id=Number(btn.dataset.id);
  if(type==='register'){
   if(!confirm('Register for this SCI event and generate your private QR ticket?'))return;
   const t=await api('/api/ecosystem/events/'+id+'/register',{method:'POST',body:{}});saved('Event registration confirmed');go('/portal/tickets/'+t.id);return;
  }
  if(type==='cancel-ticket'){
   if(!confirm('Cancel your registration and give up your seat?'))return;
   await api('/api/ecosystem/tickets/'+id+'/cancel',{method:'POST',body:{}});saved('Registration cancelled');go('/portal/tickets');return;
  }
  if(type==='copy-ticket'){
   await navigator.clipboard?.writeText(btn.dataset.code);saved('Ticket code copied');return;
  }
  if(type==='fill-checkin'){
   document.querySelector('#eco-checkin-code').value=btn.dataset.code;
   document.querySelector('#eco-checkin-code').focus();return;
  }
  if(type==='template-toggle'){
   await api('/api/ecosystem/templates/'+id,{method:'PATCH',body:{enabled:btn.dataset.enabled!=='true'}});saved('Template availability updated');render();return;
  }
  if(type==='readiness'){
   const f=document.querySelector('[data-proposal-form]'),output=document.querySelector('#eco-readiness-result');if(!f?.dataset.id){output.textContent='Save the draft first to receive a database-based readiness check.';return}
   const d=await api('/api/ecosystem/readiness/'+f.dataset.id);
   output.replaceChildren();let title=document.createElement('strong');title.textContent=`Core field readiness: ${d.score}%`;
   let p=document.createElement('p');p.textContent=d.missing.length?'Still required: '+d.missing.join(', '):'No required core fields are missing.';output.append(title,p);
   for(const t of d.suggestions){let note=document.createElement('p');note.textContent='Consider: '+t;output.append(note)}return;
  }
  if(type==='conflicts'){
   const f=document.querySelector('[data-proposal-form]'),output=document.querySelector('#eco-conflict-result');
   const start=f?.elements.start_at?.value,end=f?.elements.end_at?.value,venue=f?.elements.venue?.value;
   if(!start||!end||!venue?.trim()){output.textContent='Enter a proposed start, end, and venue first to check for other SCI events.';return}
   const params=new URLSearchParams({start_at:start,end_at:end,venue:venue,...(f.dataset.id?{exclude_proposal_id:f.dataset.id}:{})});
   const data=await api('/api/ecosystem/conflicts?'+params);
   output.replaceChildren();const head=document.createElement('strong');head.textContent=data.conflicts.length?`${data.conflicts.length} possible scheduling overlap(s)`:'No overlap with currently approved events at that venue';output.append(head);
   for(const c of data.conflicts){let line=document.createElement('p');line.textContent=`${c.title} — ${c.start_at} to ${c.end_at}`;output.append(line)}
   let note=document.createElement('small');note.textContent='Advisory only: this does not book or reserve a room. SCI must confirm venue availability.';output.append(note);return;
  }
  if(type==='template-apply'){
   const f=document.querySelector('[data-proposal-form]'),picker=document.querySelector('#eco-template-picker'),sel=picker?.selectedOptions[0];if(!sel?.dataset.fields)return;
   if(!confirm('Prefill this draft with the selected template? Existing matching form values will be replaced.'))return;
   const values=JSON.parse(sel.dataset.fields);for(const [key,v] of Object.entries(values)){const input=f.elements[key];if(!input)continue;if(input.type==='checkbox')input.checked=Boolean(v);else input.value=v;input.dispatchEvent(new Event('change',{bubbles:true}))}toast('Template fields applied. Check the details and save your proposal draft.');return;
  }
  if(type==='camera-start'){
   const wrap=document.querySelector('.eco-camera-wrap'),video=document.querySelector('#eco-scanner-video');
   if(!('BarcodeDetector' in window))throw Error('This browser does not support built-in QR scanning. Use the ticket code field instead.');
   if(!navigator.mediaDevices?.getUserMedia)throw Error('Camera permission or secure context unavailable. Enter a ticket code manually.');
   stopCamera();activeCamera=await navigator.mediaDevices.getUserMedia({video:{facingMode:'environment'}});video.srcObject=activeCamera;wrap.hidden=false;
   const detector=new BarcodeDetector({formats:['qr_code']});const poll=async()=>{if(!activeCamera)return;
    try{const found=await detector.detect(video);if(found.length){const code=found[0].rawValue||'';if(code.startsWith('SCI-')){document.querySelector('#eco-checkin-code').value=code;stopCamera();wrap.hidden=true;document.querySelector('#eco-checkin-code').focus();toast('QR captured. Confirm attendance to check in.');return}}}catch{}
    scanTimer=setTimeout(poll,400);
   };poll();return;
  }
  if(type==='camera-stop'){stopCamera();document.querySelector('.eco-camera-wrap').hidden=true;return}
  if(type==='studio-select'){window._sciStudioPick?.(btn.dataset.key);return}
  if(type==='studio-mobile'||type==='studio-desktop'){
   const frame=document.querySelector('#eco-site-preview');frame.classList.toggle('mobile',type==='studio-mobile');return;
  }
 }
 document.addEventListener('click',async event=>{
  const button=event.target.closest?.('[data-eco]');if(!button)return;
  event.preventDefault();button.disabled=true;try{await ecoClick(button)}catch(e){toast(e.message||'Could not complete that action',true);window.SCI_BOT?.react?.('sorry')}finally{button.disabled=false}
 });
 document.addEventListener('submit',async event=>{
  const form=event.target;if(!form.matches('[data-eco-form]'))return;
  event.preventDefault();const kind=form.dataset.ecoForm,data=Object.fromEntries(new FormData(form)),submitter=event.submitter;
  if(submitter)submitter.disabled=true;
  try{
   if(kind==='engagement'){
    const payload={capacity:Number(data.capacity||0),registration_open:!!form.elements.registration_open.checked,
     feedback_open:!!form.elements.feedback_open.checked,certificates_enabled:!!form.elements.certificates_enabled.checked};
    await api('/api/ecosystem/engagement/'+form.dataset.id,{method:'PATCH',body:payload});saved('Registration configuration saved');return;
   }
   if(kind==='checkin'){
    const out=await api('/api/ecosystem/check-in',{method:'POST',body:{ticket_code:data.ticket_code.trim()}});
    const target=document.querySelector('#eco-checkin-result');target.textContent=out.status==='already_checked_in'?'This ticket was already checked in.':'Attendance confirmed for '+out.name;
    saved(out.status==='checked_in'?'Participant check-in recorded':'Attendance was already recorded');render();return;
   }
   if(kind==='feedback'){
    await api('/api/ecosystem/tickets/'+form.dataset.id+'/feedback',{method:'POST',body:{rating:Number(data.rating),comment:data.comment}});
    saved('Thank you. Your event feedback was recorded');render();return;
   }
   if(kind==='template'){
    const payload={name:data.name,description:data.description,category:data.category,
     fields:{category:data.category,rationale:data.rationale,objectives:data.objectives,agenda:data.agenda}};
    await api('/api/ecosystem/templates',{method:'POST',body:payload});saved('Proposal template created');render();return;
   }
   if(kind==='media'){
    const fd=new FormData(form);await api('/api/ecosystem/media',{method:'POST',body:fd});saved('Image uploaded as a private draft');render();return;
   }
   if(kind==='media-edit'){
    await api('/api/ecosystem/media/'+form.dataset.id,{method:'PATCH',body:{alt:data.alt,published:!!form.elements.published.checked}});
    saved('Media visibility saved');render();return;
   }
   if(kind==='content'){
    const key=data.key,payload={value:key==='hero_media_id'?data.media_value:key==='hero_media_position'?`${document.querySelector('#eco-image-x').value}% ${document.querySelector('#eco-image-y').value}%`:data.value,
     version:Number(data.version),publish:submitter?.value==='publish'};
    const out=await api('/api/ecosystem/content/'+key,{method:'PUT',body:payload});
    form.elements.version.value=out.version;
    const list=await api('/api/ecosystem/content');studioData=list;
    saved(payload.publish?'Changes published to the SCI website':'Content draft saved');
    if(payload.publish){document.querySelector('#eco-site-preview')?.contentWindow?.location?.reload()}
    return;
   }
  }catch(err){toast(err.message||'Could not save data',true);window.SCI_BOT?.react?.('sorry')}
  finally{if(submitter)submitter.disabled=false}
 });
 window.SCI_ECOSYSTEM=ECO;
})();
