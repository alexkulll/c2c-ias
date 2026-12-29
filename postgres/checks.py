"""Испытания внутри откатываемых точек сохранения."""
import psycopg

def check_demo(c,build):
    for sql in [
        'insert into dialog values(9999,1,102)',
        "insert into deal values(9999,1,151,now(),null)",
        "insert into ack values(1,'S',now())",
    ]:
        try:
            with c.transaction():
                c.execute(sql)
        except psycopg.errors.UniqueViolation:
            continue
        raise AssertionError(sql)
    with c.transaction(force_rollback=True):
        c.execute("update deal set canceled=reserved+interval '2 days' where id=1")
        assert build(c)[1][2]==239
        assert c.execute('select sale from fact where ad_id=1').fetchone()==(0,)
    with c.transaction(force_rollback=True):
        c.execute("insert into ack select 13,'B',reserved+interval '4 hours' from deal where id=13")
        assert build(c)[1][2]==241
    with c.transaction(force_rollback=True):
        c.execute("delete from fact")
    assert c.execute("select count(*),sum(sale) from fact").fetchone()==(960,240)
    print('F03-F06, cancellation, confirmation, atomic rollback OK')

