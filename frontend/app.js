const API_BASE = "http://localhost:8000";

let leadsData = [];
let currentFilters = {};

document.getElementById("radius").addEventListener("input", e=>{document.getElementById("radiusVal").textContent=e.target.value+" km"});
document.getElementById("numLeads").addEventListener("input", e=>{document.getElementById("numVal").textContent=e.target.value});
document.getElementById("minRating").addEventListener("input", e=>{document.getElementById("ratingVal").textContent=e.target.value});

document.getElementById("huntBtn").addEventListener("click", async()=>{
  const btn = document.getElementById("huntBtn");
  btn.disabled=true; btn.innerHTML="⏳ Hunting...";
  const natural = document.getElementById("naturalQuery").value.trim();

  let payload, endpoint;
  if(natural){
    endpoint="/search/natural";
    payload={
      query:natural,
      radius_km: parseInt(document.getElementById("radius").value),
      num_leads: parseInt(document.getElementById("numLeads").value),
      analyze:true
    };
  }else{
    endpoint="/search";
    payload={
      business_type: document.getElementById("businessType").value,
      city: document.getElementById("city").value || null,
      country: document.getElementById("country").value || null,
      radius_km: parseInt(document.getElementById("radius").value),
      num_leads: parseInt(document.getElementById("numLeads").value),
      min_rating: parseFloat(document.getElementById("minRating").value)|| null,
      min_reviews: parseInt(document.getElementById("minReviews").value)|| null,
      has_website: document.getElementById("hasWebsite").value,
      only_outdated: document.getElementById("onlyOutdated").checked,
      analyze:true,
      enrich:true
    };
  }

  try{
    const res = await fetch(API_BASE+endpoint,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
    if(!res.ok) throw new Error(await res.text());
    const data = await res.json();
    leadsData = data.leads;
    currentFilters = data.filters;
    renderMetrics(data.metrics);
    renderTable(leadsData);
    // store search id for export
    window.lastSearchId = data.search_id;
  }catch(e){
    // Fallback: try OSM direct demo if API down
    console.error(e);
    alert("API not reachable at "+API_BASE+" – Run: uvicorn api.main:app --reload\nError: "+e.message);
    // Simulate with empty to keep UI
    renderTable([]);
  }finally{
    btn.disabled=false; btn.innerHTML='<i class="ri-rocket-2-line"></i> Hunt Leads';
  }
});

function renderMetrics(m){
  const container = document.getElementById("metrics");
  if(!m){container.innerHTML="";return;}
  container.innerHTML=`
    <div class="metric-card"><b>Found</b><div>${m.businesses_found}</div><small>Businesses</small></div>
    <div class="metric-card"><b>Qualified</b><div>${m.qualified_leads}</div><small>Score>60</small></div>
    <div class="metric-card"><b>Avg Web Score</b><div>${m.average_website_score}</div><small>/100</small></div>
    <div class="metric-card"><b>Avg Lead Score</b><div>${m.average_lead_score}</div><small>/100</small></div>
    <div class="metric-card"><b>No Website</b><div>${m.businesses_without_websites}</div><small>Opportunities</small></div>
    <div class="metric-card"><b>Need Redesign</b><div>${m.businesses_needing_redesign}</div><small>Score<50</small></div>
    <div class="metric-card"><b>Avg Rating</b><div>${m.average_google_rating}★</div><small>Google</small></div>
    <div class="metric-card"><b>Pipeline</b><div>${m.estimated_total_value}</div><small>Est. value</small></div>
  `;
}

function renderTable(leads){
  const tbody = document.getElementById("tableBody");
  const filter = document.getElementById("searchTable").value.toLowerCase();
  const prioFilter = document.getElementById("priorityFilter").value;
  
  let filtered = leads.filter(l=>{
    if(filter && ! ( (l.business_name||"").toLowerCase().includes(filter) || (l.category||"").toLowerCase().includes(filter) || (l.address||"").toLowerCase().includes(filter) )) return false;
    if(prioFilter!=="all" && l.lead_score?.priority !== prioFilter) return false;
    return true;
  });

  if(filtered.length===0){
    tbody.innerHTML=`<tr><td colspan="11" class="empty">No leads match filter – try broader search</td></tr>`;
    return;
  }

  tbody.innerHTML = filtered.map((lead,i)=>{
    const ws = lead.website_analysis?.score ?? 0;
    const ls = lead.lead_score?.total_score ?? 0;
    const prio = lead.lead_score?.priority ?? "Low";
    const badgeClass = prio.toLowerCase().replace(" ","-");
    const wsClass = ws<40?"score-low":ws<70?"score-mid":"score-high";
    const lsClass = ls<40?"score-low":ls<70?"score-mid":"score-high";
    return `<tr>
      <td title="${lead.business_name}">${lead.business_name}</td>
      <td>${lead.category}</td>
      <td title="${lead.address||''}">${(lead.address||'').slice(0,35)}</td>
      <td>${lead.google_rating||'-'}★</td>
      <td>${lead.review_count||0}</td>
      <td title="${lead.website_url||'No Website'}">${lead.website_url ? `<a href="${lead.website_url}" target="_blank">Link</a>` : 'No Website'}</td>
      <td><span class="score ${wsClass}">${ws}</span></td>
      <td><span class="score ${lsClass}">${ls}</span></td>
      <td><span class="badge badge-${badgeClass}">${prio}</span></td>
      <td title="${(lead.recommended_services||[]).join(', ')}">${(lead.recommended_services||[])[0]||''}</td>
      <td><button onclick="showDetail(${i})"><i class="ri-eye-line"></i></button></td>
    </tr>`;
  }).join("");
}

document.getElementById("searchTable").addEventListener("input", ()=>renderTable(leadsData));
document.getElementById("priorityFilter").addEventListener("change", ()=>renderTable(leadsData));

window.showDetail = (idx)=>{
  const lead = leadsData[idx];
  const panel = document.getElementById("detailPanel");
  panel.classList.remove("hidden");
  const wa = lead.website_analysis || {};
  const ls = lead.lead_score || {};
  panel.innerHTML=`
    <div style="display:flex;justify-content:space-between;align-items:center"><h2>${lead.business_name} – ${lead.category}</h2><button onclick="document.getElementById('detailPanel').classList.add('hidden')">Close</button></div>
    <div class="detail-grid">
      <div>
        <p><b>Address:</b> ${lead.address||'N/A'} | <b>Rating:</b> ${lead.google_rating}★ (${lead.review_count} reviews) | <b>Maps:</b> <a href="${lead.google_maps_url}" target="_blank">Open</a></p>
        <p><b>Website:</b> ${lead.website_url||'No Website'} – Score ${wa.score||0}/100 (SEO ${wa.seo_score||0}, Perf ${wa.performance_score||0}, Mobile ${wa.mobile_score||0}, Sec ${wa.security_score||0})</p>
        <p><b>Load:</b> ${wa.load_time_ms||'?'}ms | <b>Size:</b> ${wa.page_size_kb||'?'}KB | <b>SSL:</b> ${wa.has_ssl?'Yes':'No'} | <b>Tech:</b> ${(wa.technologies||[]).join(', ')}</p>
        <h4>🔴 Red Flags</h4><ul>${(wa.red_flags||[]).map(f=>`<li class="flag">${f}</li>`).join('')}</ul>
        <h4>🟢 Strengths</h4><ul>${(wa.strengths||[]).map(s=>`<li class="strength">${s}</li>`).join('')||'<li>None</li>'}</ul>
        <h4>💡 AI Insight</h4><p>${lead.ai_insight||''}</p>
        <p><b>Recommended:</b> ${(lead.recommended_services||[]).join(', ')}</p>
        <p><b>Budget:</b> ${ls.estimated_budget||''} – ${ls.budget_reasoning||''} | <b>Lead Score:</b> ${ls.total_score||0} (${ls.probability||''}) | Urgency ${ls.urgency_score||0}</p>
        <p><b>Contact:</b> ${lead.email||'N/A'} | ${lead.phone||'N/A'}</p>
        <h4>📧 Personalized Sales Message</h4><pre>${lead.personalized_message||''}</pre>
      </div>
      <div>
        <h4>Outreach</h4>
        <div class="tabs"><span class="tab active" onclick="switchTab(this,'email')">Email</span><span class="tab" onclick="switchTab(this,'linkedin')">LinkedIn</span><span class="tab" onclick="switchTab(this,'phone')">Phone</span><span class="tab" onclick="switchTab(this,'whatsapp')">WhatsApp</span></div>
        <div id="tab-email"><pre>${lead.contact_strategy?.cold_email||''}</pre></div>
        <div id="tab-linkedin" class="hidden"><pre>${lead.contact_strategy?.linkedin_message||''}</pre></div>
        <div id="tab-phone" class="hidden"><pre>${lead.contact_strategy?.phone_script||''}</pre></div>
        <div id="tab-whatsapp" class="hidden"><pre>${lead.contact_strategy?.whatsapp||''}</pre></div>
      </div>
    </div>
  `;
  panel.scrollIntoView({behavior:"smooth"});
};

window.switchTab=(el,name)=>{
  document.querySelectorAll(".tab").forEach(t=>t.classList.remove("active"));
  el.classList.add("active");
  document.querySelectorAll("[id^='tab-']").forEach(d=>d.classList.add("hidden"));
  document.getElementById("tab-"+name).classList.remove("hidden");
};

document.getElementById("exportBtn").addEventListener("click",()=>{
  const fmt = document.getElementById("exportFormat").value;
  if(!leadsData.length){alert("No data");return;}
  if(fmt==="csv"){
    const headers=["Business","Category","Location","Rating","Reviews","Website","Website Score","Lead Score","Priority","Recommended","Email","Phone","Maps","Notes"];
    const rows = leadsData.map(l=>[
      `"${(l.business_name||'').replace(/"/g,'""')}"`,
      l.category,
      `"${(l.address||'').replace(/"/g,'""')}"`,
      l.google_rating||0,
      l.review_count||0,
      l.website_url||'',
      l.website_analysis?.score||0,
      l.lead_score?.total_score||0,
      l.lead_score?.priority||'',
      `"${(l.recommended_services||[]).join('; ').replace(/"/g,'""')}"`,
      l.email||'',
      l.phone||'',
      l.google_maps_url||'',
      `"${(l.ai_insight||'').replace(/"/g,'""')}"`
    ].join(","));
    const csv = [headers.join(","),...rows].join("\n");
    downloadFile(csv, `leads_${Date.now()}.csv`, "text/csv");
  }else if(fmt==="json"){
    downloadFile(JSON.stringify(leadsData,null,2), `leads_${Date.now()}.json`, "application/json");
  }else if(fmt==="md"){
    // simple md
    let md = "# Leads\n\n| Business | Category | Rating | Reviews | WebScore | LeadScore | Priority |\n|---|---|---|---|---|---|---|\n";
    leadsData.forEach(l=>{md+=`| ${l.business_name} | ${l.category} | ${l.google_rating} | ${l.review_count} | ${l.website_analysis?.score||0} | ${l.lead_score?.total_score||0} | ${l.lead_score?.priority} |\n`;});
    downloadFile(md, `leads_${Date.now()}.md`, "text/markdown");
  }else{
    if(window.lastSearchId){
      window.open(`${API_BASE}/export/${window.lastSearchId}?format=${fmt}`, "_blank");
    }else{
      alert("Excel/PDF export requires backend running: uvicorn api.main:app --port 8000 then search again via frontend which uses API. Or use CLI: python -m app.cli --export excel");
    }
  }
});

function downloadFile(content, name, type){
  const blob = new Blob([content],{type}); const url=URL.createObjectURL(blob);
  const a=document.createElement("a");a.href=url;a.download=name;a.click();URL.revokeObjectURL(url);
}

// Demo load with query param ?demo
if(new URLSearchParams(window.location.search).has("demo")){
  document.getElementById("city").value="Paris"; document.getElementById("country").value="France";
}

document.getElementById("closeModal").onclick=()=>document.getElementById("modal").classList.add("hidden");
