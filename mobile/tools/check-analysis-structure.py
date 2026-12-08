"""Exercise all new analysis comparisons with actual shared article/lab/quiz code."""
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[2];DIST=ROOT/'sites/nastran-learning/dist';OUT=ROOT/'mobile/.qa/structure-analysis';OUT.mkdir(parents=True,exist_ok=True)
with sync_playwright() as pw:
 b=pw.chromium.launch(headless=True,executable_path='C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')
 page=b.new_page(viewport={'width':390,'height':844});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 for filename,picker in [('analysis.html','#analysis-picker'),('theory.html','#theory-picker')]:
  for key in ['thick-cylinder','prestressed-modes']:
   page.goto((DIST/filename).as_uri()+'#'+key+'/old-model/results')
   page.evaluate('dispatchEvent(new Event("hashchange"))')
   expect(page.get_by_role('heading',name='この記事は掲載を終了しました')).to_be_visible()
   assert page.locator(f'{picker} option[value="{key}"]').count()==0
   assert page.locator(f'a[href^="{filename}#{key}"]').count()==0
 page.goto((DIST/'analysis.html').as_uri()+'#index')
 routes=page.evaluate("()=>AnalysisScenarios.buckling.models.map(m=>['buckling',m.id])")
 answers=0
 for key,model in routes:
  page.goto((DIST/'analysis.html').as_uri()+'#'+key+'/'+model)
  page.evaluate('dispatchEvent(new Event("hashchange"))')
  assert page.locator('#analysis-example-picker').input_value()==model
  assert page.locator('.element-key > ul > li').count()==1
  model_text=page.locator('[data-analysis-panel="model"]').inner_text()
  assert 'undefined' not in model_text
  assert page.locator('[data-analysis-tab="quiz"]').count()==0
  # Physical diagrams and plots contain symbols only; explanatory text is outside SVG.
  texts=page.locator('.analysis-scenario-figure svg text,[data-structure-lab] svg text').all_text_contents()
  import re
  assert not any(re.search('[\u3040-\u30ff\u3400-\u9fff]',t) for t in texts),(model,texts)
  for tab in ['model','input','results']:
   page.locator('[data-analysis-tab="'+tab+'"]').click()
   for width in [320,390,768]:
    page.set_viewport_size({'width':width,'height':844})
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(model,tab,width)
   page.set_viewport_size({'width':390,'height':844})
  page.locator('[data-analysis-tab="results"]').click()
  assert page.locator('[data-analysis-panel="input"] .aq-q').count()==0
  q=page.locator('#analysis-quiz-results .aq-q')
  assert q.count()==1 and q.locator('.aq-evidence li').count()>=1
  answer=page.evaluate('([k,m])=>AnalysisDiagnostics.resolve(k,m).questions[0].answer',[key,model])
  q.locator('.aq-opt').nth((answer+1)%3).click()
  assert '不正解です' in q.locator('.aq-result').inner_text()
  q.locator('.aq-opt').nth(answer).click()
  assert '正解です' in q.locator('.aq-result').inner_text()
  assert q.locator('.aq-verify ol li').count()>=2
  assert q.locator('.aq-opt').nth(answer).get_attribute('aria-pressed')=='true'
  answers+=1
  page.locator('[data-analysis-tab="model"]').click()
  extra=page.locator('[data-analysis-panel="model"] > details')
  if extra.count():
   extra.evaluate('e=>e.open=true')
  lab=page.locator('[data-structure-lab]')
  if lab.count():
   for control in lab.locator('input[type="range"]').all():
    for edge in ['min','max']:
     control.evaluate('(e,edge)=>{e.value=e[edge];e.dispatchEvent(new Event("input",{bubbles:true}));}',edge)
     assert '図を描けませんでした' not in lab.inner_text()
   for control in lab.locator('select').all():
    for value in control.locator('option').evaluate_all('es=>es.map(e=>e.value)'):
     control.select_option(value)
     assert '図を描けませんでした' not in lab.inner_text()
   for width in [320,390,768]:
    page.set_viewport_size({'width':width,'height':844});assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
   page.set_viewport_size({'width':390,'height':844});lab.screenshot(path=str(OUT/(model+'-lab.png')))
  page.locator('[data-analysis-tab="input"]').click()
  if model in ['buck-fixed-pinned','buck-blocked']:
   assert page.locator('#analysis-original-input').count()==0
  links=page.locator('[data-analysis-panel="input"] a[href^="bulk.html#"]')
  assert links.count()>0
  links.first.click();assert page.locator('#card-picker').count()==1
  page.go_back();assert page.locator('#analysis-example-picker').input_value()==model
  assert page.locator('[data-analysis-tab="input"]').get_attribute('aria-selected')=='true'
  page.locator('[data-analysis-tab="model"]').click()
  page.screenshot(path=str(OUT/(model+'-article.png')))
 assert answers==5
 assert not errors,errors;b.close()
 print('PASS: 5 buckling comparisons, 5 diagnoses, retired routes in both tabs, all controls, card/back links, language-neutral figures and 320/390/768px.')
