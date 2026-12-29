from pathlib import Path
import os,sys,json,secrets,hashlib,hmac,threading,webbrowser,time,traceback
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import psycopg
from psycopg.rows import dict_row
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
tokens={}
def check(ok,msg):
    if not ok: raise ValueError(msg)
def value(d,k,n=200):
    x=str(d.get(k,'')).strip()
    check(0<len(x)<=n and '\x00' not in x,'Проверьте поле '+k)
    return x
def key(password,salt=None):
    salt=salt or secrets.token_hex(16)
    return salt+':'+hashlib.pbkdf2_hmac('sha256',password.encode(),salt.encode(),200000).hex()
def connect():
    return psycopg.connect(os.environ['DATABASE_URL'],row_factory=dict_row,options='-c timezone=UTC -c search_path=c2c_show',connect_timeout=4)
def num(c):
    return c.execute("select nextval('market_no') id").fetchone()['id']
def person(c,login,pwd,name,admin=False):
    i=num(c)
    c.execute('insert into account values(%s)',(i,))
    c.execute('insert into person values(%s,%s,%s,%s,%s)',(i,login,name,key(pwd),admin))
    return i
def publish(c,u,title,desc,cat,loc,price,pic):
    check(1<=cat<=4 and 1<=loc<=3 and 0<price<=100000000 and 0<=pic<8,'Проверьте категорию, город и цену')
    i=num(c)
    c.execute("insert into ad values(%s,%s,%s,%s,%s,clock_timestamp())",(i,u,cat,loc,price))
    c.execute('insert into listing values(%s,%s,%s,%s)',(i,title,desc,pic))
    return i
def setup():
    with connect() as c:
        c.execute((ROOT/'postgres/schema.sql').read_text('utf8'))
        if not c.execute('select 1 from account limit 1').fetchone():
            for t in 'account city category ad withdrawal dialog msg deal ack'.split():
                with c.cursor().copy('COPY '+t+' FROM STDIN WITH (FORMAT CSV,HEADER true)') as cp:
                    cp.write((ROOT/'data'/(t+'.csv')).read_text('utf-8-sig'))
        c.execute((HERE/'market.sql').read_text('utf8'))
        if not c.execute('select 1 from person limit 1').fetchone():
            s=person(c,'seller','demo','Мария')
            person(c,'buyer','demo','Алексей')
            person(c,'admin','demo','Администратор',True)
            for i,(title,desc,cat,price) in reversed(list(enumerate([
              ('Городской велосипед','Рама M, колёса 28 дюймов. Обслужен перед сезоном. Можно осмотреть и прокатиться.',1,14500),
              ('Наушники Studio','Беспроводные, мягкие амбушюры. В комплекте чехол и кабель USB-C.',2,4200),
              ('Кресло для чтения','Мягкая обивка, дубовые ножки. Ширина 72 см. Самовывоз.',3,7900),
              ('Плёночная камера','Объектив 50 мм. Экспонометр работает, ремень в комплекте.',2,8600),
              ('Скейтборд Cruiser','Дека из клёна, новые колёса. Есть небольшие следы использования.',4,3600),
              ('Настольная лампа','Металлический корпус, регулируемый наклон. Лампочка в комплекте.',3,1850),
              ('Рюкзак 24 л','Два отделения, карман для ноутбука и плотная спинка.',4,2300),
              ('Портативная колонка','Bluetooth, зарядка USB-C. Покажу работу при встрече.',2,2950)]))):
                publish(c,s,title,desc,cat,[1,1,2,3,1,2,3,1][i],price,i)
        c.execute("""create or replace view live_stats as
         select cat,loc,count(*) listings,count(*) filter(where state='open') available,
         count(*) filter(where state='hold') reserved,count(*) filter(where state='sold') sold,
         count(*) filter(where exists(select from dialog d join msg m on m.dialog_id=d.id where d.ad_id=shop.id)) contacts
         from shop group by cat,loc""")
def run(c,d,user):
    action=d['action']
    def many(sql,*p):return c.execute(sql,p).fetchall()
    def one(sql,*p):return c.execute(sql,p).fetchone()
    if action in ('login','register'):
        login=value(d,'login',32).lower()
        pwd=value(d,'password',100)
        if action=='register':
            check(login.isalnum() and len(login)>=3 and len(pwd)>=6,'Логин от 3 букв или цифр, пароль от 6 символов')
            person(c,login,pwd,value(d,'name',40))
        row=one('select * from person where login=%s',login)
        check(row and hmac.compare_digest(key(pwd,row['verifier'].split(':')[0]),row['verifier']),'Неверный логин или пароль')
        return {'session':row['id']}
    me=one('select id,name,login,administrator from person where id=%s',user) if user else None
    if action=='home':
        rows=many("""select id,seller,owner,title,description,picture,price,cat,loc,published,state,
            case when seller=%s or buyer=%s then order_id end order_id
            from shop where state='open' or seller=%s or buyer=%s order by id desc""",user,user,user,user)
        orders=many('select * from orders_live where seller=%s or buyer=%s order by id desc',user,user) if me else []
        chats=many("""select d.id,d.ad_id,d.buyer,a.seller,l.title,case when a.seller=%s then b.name else s.name end partner,
              (select body from note n join msg m on m.id=n.msg_id where m.dialog_id=d.id order by m.id desc limit 1) last
              from dialog d join ad a on a.id=d.ad_id join listing l on l.ad_id=a.id join person b on b.id=d.buyer
              join person s on s.id=a.seller where a.seller=%s or d.buyer=%s order by d.id desc""",user,user,user) if me else []
        return dict(me=me,items=rows,orders=orders,chats=chats)
    check(me,'Войдите в аккаунт')
    if action in ('admin','db'):
        check(me['administrator'],'Доступ только администратору')
        if action=='admin':
            return dict(stats=many('select * from live_stats order by cat,loc'),orders=many('select * from orders_live order by id desc'),version=one('select version() v')['v'],history=many("""with f as (
              select a.id,a.cat,exists(select from dialog d join msg m on m.dialog_id=d.id where d.ad_id=a.id and m.sent>=published and m.sent<published+interval '30 days') contact,
              exists(select from deal x join ack b on b.deal_id=x.id and b.party='B' join ack s on s.deal_id=x.id and s.party='S'
              where x.ad_id=a.id and canceled is null and greatest(s.ts,b.ts)<published+interval '30 days') sale
              from ad a where a.published+interval '30 days'<=timestamp '2026-06-01')
              select cat,count(*) n,sum(contact::int) contacts,sum(sale::int) sold from f group by cat order by cat"""))
        qs={
          'orders_live':'SELECT * FROM orders_live ORDER BY id DESC',
          'deal':'SELECT d.* FROM deal d JOIN listing l ON l.ad_id=d.ad_id ORDER BY id DESC',
          'ack':'SELECT k.* FROM ack k JOIN reservation r USING(deal_id) ORDER BY ts DESC',
          'ad':'SELECT a.*,l.title FROM ad a JOIN listing l ON l.ad_id=a.id ORDER BY id DESC',
          'dialog':'SELECT d.* FROM dialog d JOIN listing l USING(ad_id) ORDER BY id DESC',
          'msg':'SELECT m.* FROM msg m JOIN dialog d ON d.id=m.dialog_id JOIN listing l USING(ad_id) ORDER BY m.id DESC',
          'live_stats':'SELECT * FROM live_stats ORDER BY cat,loc',
          'server':'SELECT current_database() AS database, current_schema() AS schema, inet_server_port() AS port, version() AS version'}
        sql=qs[d['table']]+' LIMIT 100'
        cur=c.execute(sql)
        return dict(query=sql,cols=[x.name for x in cur.description],rows=cur.fetchall())
    check(not me['administrator'],'Используйте обычный аккаунт')
    if action=='publish':
        return dict(id=publish(c,user,value(d,'title',70),value(d,'description',900),int(d['cat']),int(d['loc']),int(d['price']),int(d['picture'])))
    if action=='chat':
        i=int(d['id'])
        check(one('select d.id from dialog d join ad a on d.ad_id=a.id join listing l on l.ad_id=a.id where d.id=%s and (a.seller=%s or d.buyer=%s)',i,user,user),'Чат недоступен')
        return dict(messages=many('select n.body,n.author,m.sent from msg m join note n on n.msg_id=m.id where m.dialog_id=%s order by m.id',i))
    aid=int(d['ad'])
    check(one('select id from ad where id=%s for update',aid),'Объявление не найдено')
    a=one('select * from shop where id=%s',aid)
    check(a,'Объявление не найдено')
    owner=a['seller']==user
    if action=='withdraw':
        check(owner and a['state']=='open','Снять можно только своё свободное объявление')
        c.execute('insert into withdrawal values(%s,clock_timestamp())',(aid,))
        return {}
    if action in ('message','order'):
        buyer=int(d['buyer']) if owner else user
        check(not owner or (action=='message' and one('select id from dialog where ad_id=%s and buyer=%s',aid,buyer)),'Нельзя заказать свой товар')
        check(a['state']=='open' or (action=='message' and buyer==a['buyer']),'Объявление уже недоступно')
        chat=one('insert into dialog values(%s,%s,%s) on conflict(ad_id,buyer) do update set buyer=excluded.buyer returning id',num(c),aid,buyer)['id']
        msg=num(c)
        text=value(d,'text',500)
        c.execute('insert into msg values(%s,%s,clock_timestamp())',(msg,chat))
        c.execute('insert into note values(%s,%s,%s)',(msg,user,('Заказ. '+text) if action=='order' else text))
        if action=='order':
            order=num(c)
            c.execute('insert into deal values(%s,%s,%s,clock_timestamp(),NULL)',(order,aid,user))
            c.execute('insert into reservation values(%s,%s,%s)',(order,a['price'],text))
            return dict(order=order)
        return dict(chat=chat)
    check(a['state']=='hold' and a['order_id']==int(d['order']) and (owner or a['buyer']==user),'Заказ уже закрыт или принадлежит другому пользователю')
    if action=='cancel':
        c.execute('update deal set canceled=clock_timestamp() where id=%s',(a['order_id'],))
    elif action=='confirm':
        c.execute('insert into ack values(%s,%s,clock_timestamp()) on conflict do nothing',(a['order_id'],'S' if owner else 'B'))
    else: raise ValueError('Неизвестная команда')
    return {}

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def reply(self,obj,code=200,session=None,html=False):
        data=obj if html else json.dumps(obj,ensure_ascii=False,default=str).encode()
        self.send_response(code)
        self.send_header('Content-Type',('text/html' if html else 'application/json')+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Length',str(len(data)))
        if session is not None:self.send_header('Set-Cookie','nearby='+session+'; HttpOnly; SameSite=Strict; Path=/')
        self.end_headers();self.wfile.write(data)
    def do_GET(self):
        if self.path!='/':return self.reply({},404)
        self.reply((HERE/'index.html').read_bytes(),html=True)
    def do_POST(self):
        try:
            from http.cookies import SimpleCookie
            check(self.path=='/api' and self.headers.get('Content-Type')=='application/json','Неверный запрос')
            host=self.headers.get('Host','')
            check(host.split(':')[0] in ('127.0.0.1','localhost') and self.headers.get('Origin')=='http://'+host,'Недоступный адрес')
            n=int(self.headers['Content-Length']);check(0<n<16000,'Слишком большой запрос')
            d=json.loads(self.rfile.read(n))
            cookies=SimpleCookie(self.headers.get('Cookie',''))
            token=cookies['nearby'].value if 'nearby' in cookies else ''
            if d['action']=='logout':
                tokens.pop(token,None)
                return self.reply({},session='')
            with connect() as c:
                result=run(c,d,tokens.get(token))
            if 'session' in result:
                tokens.pop(token,None)
                token=secrets.token_urlsafe(32)
                tokens[token]=result['session']
                return self.reply({},session=token)
            self.reply(result)
        except psycopg.errors.UniqueViolation:self.reply({'error':'Логин занят или запись уже существует'},409)
        except (ValueError,TypeError,KeyError) as e:self.reply({'error':str(e)},400)
        except Exception:
            traceback.print_exc()
            self.reply({'error':'Не удалось выполнить операцию. Проверьте подключение к базе.'},500)

def main():
    setup()
    host=os.environ.get('HOST_WEB','127.0.0.1')
    port=int(os.environ.get('PORT_WEB','8765'))
    server=ThreadingHTTPServer((host,port),Handler)
    url='http://127.0.0.1:'+str(server.server_port)+'/'
    print('READY',url,flush=True)
    if '--open' in sys.argv:webbrowser.open(url)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=='__main__':main()

