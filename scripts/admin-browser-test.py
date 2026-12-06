from playwright.sync_api import sync_playwright
from pathlib import Path
import subprocess,json
c=json.loads(Path('content.json').read_text())
admin=subprocess.check_output(['node','--input-type=module','-e',"import fs from 'node:fs/promises';import {renderAdmin} from './scripts/render.mjs';const c=JSON.parse(await fs.readFile('content.json','utf8'));process.stdout.write(await renderAdmin(c,{url:'https://test.supabase.co',key:'test-public',adminPath:'/admin.html'}));"],text=True)
preview=subprocess.check_output(['node','--input-type=module','-e',"import fs from 'node:fs/promises';import {render} from './scripts/render.mjs';const c=JSON.parse(await fs.readFile('content.json','utf8'));process.stdout.write(await render(c,'preview'));"],text=True)
# No live authentication: this fixture replaces fetch ONLY in the browser test harness.
mock='''window.qa={content:CONTENT,revision:0,calls:[]};window.fetch=async (url,options={})=>{let result={};if(String(url).includes('/auth/v1/verify'))result={access_token:'fixture-token'};else if(String(url).includes('/auth/v1/'))result={};else{let data=JSON.parse(options.body),a=data.action;qa.calls.push(a);if(a==='load')result={content:qa.content,revision:qa.revision,role:'owner',media:[],versions:[],roles:[]};else if(a==='status')result={liveVersion:'initial',job:null};else if(a==='save'){qa.content=data.content;qa.revision++;result={revision:qa.revision}}else if(a==='preview')result={html:PREVIEW};else throw Error(a)}return new Response(JSON.stringify(result),{status:200,headers:{'Content-Type':'application/json'}})};'''.replace('CONTENT',json.dumps(c,ensure_ascii=False)).replace('PREVIEW',json.dumps(preview,ensure_ascii=False))
mock=mock.replace('</script','<\\/script')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
 for w,h in [(390,844),(1440,900)]:
  page=b.new_page(viewport={'width':w,'height':h},reduced_motion='reduce');errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_content(admin.replace('<body>','<body><script>'+mock+'</script>',1));assert page.locator('#admin-auth').is_visible();assert not page.locator('#admin-work').is_visible()
  page.locator('#otp-email').fill('qa@example.invalid');page.locator('#otp-form button').click();page.locator('#otp-code').fill('123456');page.locator('#verify-form button').click();page.locator('#admin-work').wait_for(state='visible');assert page.locator('#roles-panel').is_visible()
  assert page.evaluate('document.documentElement.scrollWidth')==w,(w,page.evaluate('document.documentElement.scrollWidth'))
  page.get_by_label('Nagłówek główny',exact=True).fill('QA — zmieniono treść');page.locator('#save-draft').click();page.wait_for_function("document.querySelector('#admin-status').textContent.includes('zapisany')");assert page.evaluate('qa.content.heroTitle')=='QA — zmieniono treść'
  page.locator('#preview').click();page.locator('#preview-dialog').wait_for(state='visible');frame=page.frame_locator('#preview-frame');frame.locator('h1').wait_for();frame.locator('[data-flow=list]').click();assert frame.locator('#flow-demo .task').count()==4;page.locator('#preview-close').click()
  page.get_by_role('button',name='Produkty i moduły',exact=True).click();assert page.locator('#editor').get_by_text('Proflow',exact=True).count()>0
  page.get_by_role('button',name='Marka i hero',exact=True).click();page.get_by_label('Nagłówek główny',exact=True).fill(c['heroTitle']);page.evaluate('window.scrollTo(0,0)');page.screenshot(path=f'/mnt/data/FractalFoundry-admin-{w}.png')
  page.locator('#logout').click();page.locator('#admin-auth').wait_for(state='visible');assert not page.locator('#admin-work').is_visible();assert not errors,errors
  print(f'PASS CMS {w}: OTP (mock), uprawnienia, zapis API (mock), podgląd, portfolio, wylogowanie; brak JS błędów');page.close()
 b.close()
