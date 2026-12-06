from playwright.sync_api import sync_playwright
from pathlib import Path
import sys
import subprocess
html=subprocess.check_output(['node','--input-type=module','-e',"import fs from 'node:fs/promises';import {render} from './scripts/render.mjs';const c=JSON.parse(await fs.readFile('content.json','utf8'));c.company.legalName='Fixture QA';c.company.privacy='Fixture QA only';c.company.email='qa@example.invalid';process.stdout.write(await render(c,'preview'));"],text=True)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
 for w,h in [(320,700),(375,812),(390,844),(430,932),(768,1024),(1024,768),(1440,900),(1920,1080)]:
  page=b.new_page(viewport={'width':w,'height':h},reduced_motion='reduce'); errs=[];page.on('pageerror',lambda e: errs.append(str(e)));page.set_content(html)
  assert page.evaluate('document.documentElement.scrollWidth')==w,(w,page.evaluate('document.documentElement.scrollWidth'))
  assert page.locator('.module').count()==40
  assert page.locator('h1').count()==1
  assert page.evaluate('''() => [...document.querySelectorAll('#public-site a[href^="#"]')].every(a=>document.getElementById(a.hash.slice(1)))''')
  page.locator('[data-flow=list]').click();assert page.locator('#flow-demo .task').count()==4
  page.locator('[data-move="0"]').click();assert 'W toku' in page.locator('#flow-demo .task').first.inner_text()
  page.locator('[data-flow=report]').click();assert page.locator('#flow-demo .bar').count()==3
  page.locator('[data-reset=flow]').click();page.locator('[data-flow=board]').click();assert page.locator('.kanban-col').count()==3
  page.locator('[data-lisa=day]').click();page.locator('[data-lisa=task]').click();page.locator('[data-lisa=email]').click();assert page.locator('[data-lisa=approve]').is_visible();page.locator('[data-lisa=approve]').click();assert 'Żadna wiadomość' in page.locator('#lisa-chat').inner_text();page.locator('[data-reset=lisa]').click();assert page.locator('#lisa-chat .bubble').count()==1
  page.locator('[data-lex="2"]').click();assert 'Karta dowodu' in page.locator('#lex-demo').inner_text();page.locator('[data-lex-next]').click();assert 'zał. 5 nr 3' in page.locator('#lex-demo').inner_text()
  page.locator('[data-expand=proflow]').click();assert page.locator('[data-modules=proflow] details[open]').count()==16
  page.locator('[data-expand=proflow]').click();assert page.locator('[data-modules=proflow] details[open]').count()==0
  page.locator('[data-product=ProLex]').click();assert page.locator('#solution').input_value()=='ProLex';assert page.locator('#contact-form button[type=submit]').is_enabled()
  assert not errs,errs
  print(f'PASS {w}×{h}: layout, 40 modułów, kotwice, demonstracje, CTA i aktywny formularz skonfigurowany, brak JS errors')
  if w in (390,1440):
   page.evaluate('window.scrollTo(0,0)');page.screenshot(path=f'/mnt/data/FractalFoundry-production-{w}.png')
  page.close()
 # HTML-first content when scripting disabled
 page=b.new_page(java_script_enabled=False,viewport={'width':390,'height':844});page.set_content(html);assert page.locator('.module').count()==40;assert page.locator('h1').is_visible();print('PASS: treść publiczna bez JavaScript');page.close();b.close()
