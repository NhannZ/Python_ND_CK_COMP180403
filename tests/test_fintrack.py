import os
import tempfile
import unittest
from datetime import date
from pathlib import Path
from io import BytesIO
import hashlib
import pandas as pd
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from fintrack.api import app
from fintrack.db import connect
from fintrack.analytics import frame, summary, timeline, by_category, budget_status, growth, month_bounds
from fintrack.files_io import parse_upload, csv_bytes, xlsx_bytes, parse_amount
from fintrack.reporting import html_report
from fintrack.charts import flow, donut

class FinTrackTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.prev=os.environ.get('FINTRACK_DB'); os.environ['FINTRACK_DB']=str(Path(self.temp.name)/'test.db')
        self.ctx=TestClient(app); self.client=self.ctx.__enter__(); self.cats=self.client.get('/categories').json(); self.exp=next(x['id'] for x in self.cats if x['name']=='Ăn uống'); self.inc=next(x['id'] for x in self.cats if x['name']=='Lương')
    def tearDown(self):
        self.ctx.__exit__(None,None,None)
        if self.prev is None: os.environ.pop('FINTRACK_DB',None)
        else: os.environ['FINTRACK_DB']=self.prev
        self.temp.cleanup()
    def payload(self,amount=100000,cat=None,dt='2026-11-10',note='Bữa trưa'):
        return {'transaction_date':dt,'category_id':cat or self.exp,'amount':amount,'payment_method':'Tiền mặt','note':note}
    def add(self,*args,**kwargs):
        r=self.client.post('/transactions',json=self.payload(*args,**kwargs)); self.assertEqual(r.status_code,201,r.text); return r.json()
    def df(self): return frame(self.client.get('/transactions').json())
    def test_crud_transaction_and_persistence(self):
        r=self.add(); ident=r['id']; self.assertEqual(self.client.get(f'/transactions/{ident}').json()['amount'],100000)
        self.assertEqual(self.client.put(f'/transactions/{ident}',json=self.payload(120000)).json()['amount'],120000)
        with connect() as c: self.assertEqual(c.execute('select amount from transactions').fetchone()[0],120000)
        self.assertEqual(self.client.delete(f'/transactions/{ident}').status_code,200); self.assertEqual(self.client.get(f'/transactions/{ident}').status_code,404)
    def test_invalid_transaction(self):
        for amount in [0,-1,1.5,'3000',True]: self.assertEqual(self.client.post('/transactions',json=self.payload(amount)).status_code,422)
        self.assertEqual(self.client.post('/transactions',json=self.payload(dt='2026-02-30')).status_code,422)
        self.assertEqual(self.client.post('/transactions',json=self.payload(cat=9999)).status_code,404)
        self.assertTrue(self.df().empty)
    def test_category_crud_and_restrict(self):
        cat=self.client.post('/categories',json={'name':'Mới','kind':'expense'}).json(); ident=cat['id']; self.assertEqual(self.client.put(f'/categories/{ident}',json={'name':'Mới 2','kind':'expense'}).status_code,200)
        self.assertEqual(self.client.delete(f'/categories/{ident}').status_code,200)
        self.add(); self.assertEqual(self.client.delete(f'/categories/{self.exp}').status_code,409)
        self.assertEqual(self.client.put(f'/categories/{self.exp}',json={'name':'Ăn uống','kind':'income'}).status_code,400)
    def test_category_inactive(self):
        row=self.add(); self.client.put(f'/categories/{self.exp}',json={'name':'Ăn uống','kind':'expense','active':False})
        self.assertEqual(self.client.post('/transactions',json=self.payload()).status_code,400)
        self.assertEqual(self.client.put(f"/transactions/{row['id']}",json=self.payload(200000)).status_code,200)
    def test_search_filter(self):
        self.add(note='BỮA TRƯA'); self.add(cat=self.inc); self.add(dt='2026-10-01')
        r=self.client.get('/transactions',params={'q':'bữa trưa','kind':'expense','start':'2026-11-01','end':'2026-11-30'}); self.assertEqual(len(r.json()),1)
        self.assertEqual(self.client.get('/transactions',params={'start':'2026-12-01','end':'2026-11-01'}).status_code,400)
    def test_budget_rules_and_crud(self):
        b={'category_id':self.exp,'month':'2026-11','limit_amount':100000}; r=self.client.post('/budgets',json=b); self.assertEqual(r.status_code,201); ident=r.json()['id']
        self.assertEqual(self.client.post('/budgets',json=b).status_code,409); self.assertEqual(self.client.post('/budgets',json={**b,'category_id':self.inc}).status_code,400); self.assertEqual(self.client.post('/budgets',json={**b,'month':'2026-13'}).status_code,422)
        self.add(150000); self.assertEqual(budget_status(self.df(),self.client.get('/budgets').json())[0]['remaining'],-50000)
        self.assertEqual(self.client.put(f'/budgets/{ident}',json={**b,'limit_amount':200000}).status_code,200); self.assertEqual(self.client.delete(f'/budgets/{ident}').status_code,200)
    def test_summary_and_category(self):
        self.add(100000); self.add(200000); self.add(1000000,cat=self.inc); s=summary(self.df()); self.assertEqual((s['income'],s['expense'],s['net']),(1000000,300000,700000)); self.assertAlmostEqual(s['saving_rate'],70); self.assertEqual(by_category(self.df()).share_pct.tolist(),[100])
    def test_zero_and_timeline(self):
        self.assertIsNone(summary(self.df())['saving_rate']); self.assertIsNone(growth(100,0)); self.assertEqual(growth(150,100),50); self.assertEqual(month_bounds('2024-02')[1].day,29)
        self.add(100000,dt='2026-11-02'); t=timeline(self.df(),date(2026,11,1),date(2026,11,3)); self.assertEqual(t.expense.tolist(),[0,100000,0]); self.assertEqual(timeline(self.df(),date(2026,10,1),date(2026,12,31),True).expense.tolist(),[0,100000,0])
    def test_import_demo_and_duplicate(self):
        raw=Path('data/demo.csv').read_bytes(); rows,errors,warnings,digest=parse_upload(raw,'demo.csv',self.cats); self.assertEqual(len(rows),64); self.assertFalse(errors)
        payload={'digest':digest,'source':'Bộ demo','origin':'demo','rows':rows}; self.assertEqual(self.client.post('/imports',json=payload).json()['inserted'],64); self.assertEqual(self.client.post('/imports',json=payload).status_code,400); self.assertEqual(len(self.client.get('/transactions',params={'origin':'demo'}).json()),64)
    def test_import_atomic(self):
        r=self.client.post('/imports',json={'digest':'a'*64,'source':'Test','origin':'demo','rows':[self.payload(),self.payload(cat=9999)]}); self.assertEqual(r.status_code,404); self.assertTrue(self.df().empty)
        with connect() as c: self.assertEqual(c.execute('SELECT count(*) FROM imports').fetchone()[0],0)
    def test_import_cleaning_and_invalid(self):
        raw='date,type,category,amount,payment_method,note\n10/11/2026, chi , Ăn uống ,"1,200",Tiền mặt, abc \n2026-11-11,chi,Ăn uống,-1,Tiền mặt,x\n'.encode(); rows,errors,_,_=parse_upload(raw,'x.csv',self.cats); self.assertEqual(rows[0]['amount'],1200); self.assertEqual(rows[0]['note'],'abc'); self.assertEqual(errors[0]['line'],3)
        self.assertEqual(parse_amount('25.000'),25000)
        with self.assertRaises(ValueError): parse_amount('1.2')
        with self.assertRaises(ValueError): parse_upload(b'a,b\n1,2','x.csv',self.cats)
    def test_xlsx_import(self):
        out=BytesIO(); pd.DataFrame([['2026-11-01','chi','Ăn uống',45000,'Tiền mặt',''] ],columns=['date','type','category','amount','payment_method','note']).to_excel(out,index=False,engine='openpyxl'); rows,errors,_,_=parse_upload(out.getvalue(),'x.xlsx',self.cats); self.assertFalse(errors); self.assertEqual(rows[0]['amount'],45000)
    def test_exports_and_escaping(self):
        self.add(note='=1+2'); self.add(note='<script>alert(1)</script>'); df=self.df(); t=timeline(df,date(2026,11,1),date(2026,11,30),True); cats=by_category(df)
        self.assertIn("'=1+2",csv_bytes(df).decode('utf-8-sig')); wb=load_workbook(BytesIO(xlsx_bytes(df,t,cats))); self.assertEqual(len(wb.sheetnames),3)
        html=html_report(df,date(2026,11,1),date(2026,11,30),'Kiểm thử'); self.assertIn('&lt;script&gt;',html); self.assertNotIn('<script>alert',html); self.assertIn('window.print()',html)
    def test_charts(self):
        self.add(); df=self.df(); t=timeline(df,date(2026,11,1),date(2026,11,30),True)
        for fig in [flow(t),flow(t,True),donut(by_category(df))]:
            out=BytesIO(); fig.savefig(out,format='png'); self.assertTrue(out.getvalue().startswith(b'\x89PNG'))
    def test_no_data_exports(self):
        df=self.df(); t=timeline(df,date(2026,11,1),date(2026,11,30),True); self.assertEqual(t.expense.tolist(),[0]); self.assertTrue(csv_bytes(df)); self.assertTrue(xlsx_bytes(df,t,by_category(df)))
    def test_reopen_database(self):
        self.add(); self.ctx.__exit__(None,None,None); self.ctx=TestClient(app); self.client=self.ctx.__enter__(); self.assertEqual(len(self.client.get('/transactions').json()),1)

if __name__=='__main__': unittest.main()
