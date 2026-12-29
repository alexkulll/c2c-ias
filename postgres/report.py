"""Статическая сводка только из фактов PostgreSQL и журналов runs."""
from html import escape
from pathlib import Path

def export(rows,runs):
    def table(labels,records):
        return '<table><tr>'+''.join('<th>'+v+'</th>' for v in labels)+'</tr>'+''.join('<tr>'+''.join('<td>'+escape(str(v))+'</td>' for v in r)+'</tr>' for r in records)+'</table>'
    page="""<!doctype html><meta charset=utf-8><title>Срез PostgreSQL</title>
<style>body{margin:4% auto;max-width:980px;background:#f1f5f7;color:#153547;font:18px/1.5 Segoe UI,Arial}table{background:white;border-collapse:collapse;width:100%}td,th{padding:10px;text-align:right;border-bottom:1px solid #dfe5eb}td:first-child,th:first-child{text-align:left}th{background:#154857;color:white}b{color:#006f5c}</style>
<b>КЛАССИФАЙД · POSTGRESQL · СИНТЕТИЧЕСКИЕ ДАННЫЕ</b><h1>Спрос за первые 30 суток</h1>"""
    page+=table(['Категория','Публикации','Контакты','Продажи','Продажи, %','Медиана, мин'],rows)
    page+='<h2>Последние успешные расчёты</h2>'+table(['Пакет','Дата среза','Строк','Расчёт, мс','Время записи (UTC)'],runs)
    page+='<p>Статическая выгрузка из fact и runs. Обновляется при запуске etl.py. Значения времени зависят от стенда.</p>'
    (Path(__file__).parent.parent/'POSTGRES.html').write_text(page,encoding='utf8')

