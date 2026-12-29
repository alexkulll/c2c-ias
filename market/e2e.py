from playwright.sync_api import sync_playwright
from pathlib import Path
import sys,time
url=sys.argv[1]
with sync_playwright() as p:
 b=p.chromium.launch(channel='msedge',headless=True)
 page=b.new_page(viewport={'width':1366,'height':840})
 page.set_default_timeout(3700)
 page.on('pageerror',lambda e: print('ERROR',e))
 page.goto(url)
 def click(s):page.get_by_role('button',name=s,exact=True).first.click()
 def see(s):page.get_by_text(s,exact=False).first.wait_for()
 def fill(n,v):page.locator('[name="'+n+'"]').last.fill(v)
 def who(n):
  if page.get_by_role('button',name='Войти',exact=True).count():click('Войти')
  else:page.locator('header button').last.click()
  click(n)
 try:
  see('Городской велосипед')
  page.screenshot(path='frontmarket.png')
  who('Продавец');see('Мария ▾');click('＋ Объявление')
  name='Тестовая гитара '+str(int(time.time()))
  fill('title',name);fill('description','В отличном состоянии');fill('price','12900')
  click('Опубликовать');see('Это ваше объявление')
  who('Покупатель');see('Алексей ▾')
  page.locator('button.product').filter(has_text=name).click()
  fill('text','Можно завтра?');click('Написать продавцу');see('Собеседник')
  click('Каталог');page.locator('button.product').filter(has_text=name).click()
  page.get_by_text('Заказать за').click();see('Я получил товар')
  click('Я получил товар');see('Ожидаем второе')
  who('Продавец');see('Мария ▾');click('Заказы');click('Я передал товар');see('Продано')
  who('Администратор');see('Обзор площадки');see(name);see('Продано')
  page.screenshot(path='adminmarket.png')
  print(page.inner_text('body')[:700])
  click('Открыть PostgreSQL');see('SELECT * FROM orders_live');see(name);click('ack');see('SELECT k.')
  print(page.inner_text('table'))
  who('Покупатель');see('Алексей ▾');page.get_by_text('Городской велосипед',exact=True).click()
  page.get_by_text('Заказать за').click();see('Я получил товар')
  page.on('dialog',lambda dialog:dialog.accept())
  click('Отменить заказ');see('Отменён');click('Каталог');see('Городской велосипед')
  print('E2E OK',flush=True)
 except Exception:
  print(page.inner_text('body')[:850]);page.screenshot(path='bad.png');raise
 finally:b.close()


