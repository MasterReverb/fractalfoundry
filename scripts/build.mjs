import fs from 'node:fs/promises';import {createHash} from 'node:crypto';import {render,renderAdmin} from './render.mjs';import {validate,migratePalette,assertLaunchReady} from './validate.mjs';
const e=process.env;let c=JSON.parse(await fs.readFile(new URL('../content.json',import.meta.url),'utf8')),v='initial';const url=e.SUPABASE_URL?.replace(/\/$/,'');const config={url:url||'',key:e.SUPABASE_ANON_KEY||'',adminPath:'/admin.html'};if(url&&e.SUPABASE_SERVICE_ROLE_KEY){const headers={apikey:e.SUPABASE_SERVICE_ROLE_KEY,Authorization:'Bearer '+e.SUPABASE_SERVICE_ROLE_KEY};let id='';if(e.INCOMING_HOOK_BODY){let body=e.INCOMING_HOOK_BODY;try{body=decodeURIComponent(body)}catch{}try{id=JSON.parse(body).id||''}catch{throw Error('Nieprawidłowy payload build hook')}if(!id)throw Error('Brak identyfikatora wersji w payloadzie')}if(id&&!/^[0-9a-f-]{36}$/i.test(id))throw Error('Invalid build payload');if(!id){const pending=await fetch(`${url}/rest/v1/ff_versions?state=eq.queued&select=id&limit=1`,{headers});if(!pending.ok)throw Error('Nie można sprawdzić kolejki publikacji');if((await pending.json()).length)throw Error('Trwa publikacja CMS. Nie uruchamiaj równoległego builda Git.')}let q=id?`id=eq.${id}&state=eq.queued`:'state=eq.published&order=published_at.desc&limit=1';const r=await fetch(`${url}/rest/v1/ff_versions?${q}&select=id,content`,{headers});if(!r.ok)throw Error('Nie można pobrać treści publikacji');const rows=await r.json();if(id&&!rows.length)throw Error('Brak wersji publikacji');if(rows.length){c=rows[0].content;v=rows[0].id}}
if(v==='initial'&&e.FF_COMPANY_JSON){const seed=JSON.parse(e.FF_COMPANY_JSON);c.company={...c.company,...seed};}if(v==='initial'&&!c.seo.canonical&&e.SITE_URL)c.seo.canonical=new URL('/',e.SITE_URL).href;migratePalette(c);validate(c);if(e.FF_REQUIRE_CONTACT==='1')assertLaunchReady(c);const html=await render(c,v,config);await fs.mkdir('public',{recursive:true});await fs.writeFile('public/index.html',html);await fs.writeFile('public/admin.html',await renderAdmin(c,config));await fs.writeFile('public/robots.txt','User-agent: *\nDisallow: /.netlify/\n'+(c.seo.canonical?'Sitemap: '+new URL('/sitemap.xml',c.seo.canonical).href+'\n':''));if(c.seo.canonical){const u=new URL(c.seo.canonical);await fs.writeFile('public/sitemap.xml',`<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>${u.href.replace(/&/g,'&amp;').replace(/</g,'&lt;')}</loc></url></urlset>`)}else await fs.rm('public/sitemap.xml',{force:true});console.log('Built',v,Buffer.byteLength(html),'bytes');

const hash=async name=>createHash('sha256').update(await fs.readFile('scripts/'+name,'utf8')).digest('base64');
const clientHash=await hash('client.js'),adminHash=await hash('admin.js'),sb=url?new URL(url).origin:'';
const base=`default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' https: data: blob:; font-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'; upgrade-insecure-requests`;
const pub=`${base}; script-src 'sha256-${clientHash}'; connect-src 'self'; frame-src 'none'`;
const adm=`${base}; script-src 'sha256-${adminHash}' 'sha256-${clientHash}'; connect-src 'self' ${sb}; frame-src 'self' blob:`;
// One combined policy permits only the two exact scripts; path-specific admin policy also permits Auth and preview.
await fs.writeFile('public/_headers',`/
  Content-Security-Policy: ${pub}
/index.html
  Content-Security-Policy: ${pub}
/admin.html
  Content-Security-Policy: ${adm}
  X-Robots-Tag: noindex, nofollow, noarchive
  Cache-Control: no-store
`);
