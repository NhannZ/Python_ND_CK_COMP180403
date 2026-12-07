from pathlib import Path
from jinja2 import Environment, FileSystemLoader, select_autoescape
from .analytics import summary,by_category
from .files_io import export_frame

def money(value): return f'{int(value):,}'.replace(',','.')+' đ'

def html_report(df,start,end,source):
    env=Environment(loader=FileSystemLoader(Path(__file__).resolve().parent.parent/'templates'),autoescape=select_autoescape(['html']))
    env.filters['money']=money
    return env.get_template('report.html').render(start=start,end=end,source=source,s=summary(df),categories=by_category(df).to_dict('records'),rows=export_frame(df).to_dict('records'))
