"""Tổng hợp dữ liệu bằng pandas. Không đưa thu nhập vào cơ cấu chi."""
import pandas as pd
from datetime import date
import calendar

COLUMNS=['id','transaction_date','category_id','category','kind','amount','payment_method','note','origin','import_source']

def frame(rows):
    df=pd.DataFrame(rows)
    for col in COLUMNS:
        if col not in df: df[col]=pd.Series(dtype='object')
    df['transaction_date']=pd.to_datetime(df['transaction_date'],errors='raise')
    df['amount']=pd.to_numeric(df['amount'],errors='raise').astype('int64')
    return df

def month_bounds(month):
    first=date.fromisoformat(month+'-01')
    return first,date(first.year,first.month,calendar.monthrange(first.year,first.month)[1])

def select_period(df,start,end):
    if start>end: raise ValueError('Khoảng ngày không hợp lệ.')
    return df.loc[df.transaction_date.between(pd.Timestamp(start),pd.Timestamp(end))].copy()

def summary(df):
    income=int(df.loc[df.kind=='income','amount'].sum())
    expense=int(df.loc[df.kind=='expense','amount'].sum())
    return {'income':income,'expense':expense,'net':income-expense,'saving_rate':(income-expense)/income*100 if income else None,'count':len(df)}

def timeline(df,start,end,monthly=False):
    selected=select_period(df,start,end)
    freq='M' if monthly else 'D'
    periods=pd.period_range(start,end,freq=freq)
    grouped=selected.assign(period=selected.transaction_date.dt.to_period(freq)).groupby(['period','kind'])['amount'].sum().unstack(fill_value=0)
    result=grouped.reindex(index=periods,columns=['income','expense'],fill_value=0).fillna(0).astype('int64')
    result['net']=result.income-result.expense
    result.index=result.index.astype(str)
    return result

def by_category(df):
    result=df.loc[df.kind=='expense'].groupby('category',as_index=False)['amount'].sum().sort_values('amount',ascending=False)
    total=result.amount.sum()
    result['share_pct']=result.amount/total*100 if total else 0.0
    return result

def budget_status(df,budgets):
    out=[]
    for b in budgets:
        start,end=month_bounds(b['month'])
        month=select_period(df,start,end)
        spent=int(month.loc[(month.kind=='expense') & (month.category_id==b['category_id']),'amount'].sum())
        limit=b['limit_amount']
        out.append({**b,'spent':spent,'remaining':limit-spent,'used_pct':spent/limit*100,'status':'Vượt ngân sách' if spent>limit else 'Hết ngân sách' if spent==limit else 'Sắp hết' if spent>=limit*.8 else 'Trong hạn mức'})
    return out

def growth(current,previous):
    return (current-previous)/previous*100 if previous else None
