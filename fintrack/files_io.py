"""Nhập CSV/XLSX, chuẩn hóa và kiểm tra từng dòng trước khi gửi API."""
from io import BytesIO
from datetime import datetime, date
from decimal import Decimal, InvalidOperation
import hashlib
import re
import pandas as pd
from .models import TransactionIn, METHODS

FIELDS=['date','type','category','amount','payment_method','note']

def parse_date(value):
    if isinstance(value,(datetime,date)): return value.date() if isinstance(value,datetime) else value
    value=str(value).strip()
    for fmt in ('%Y-%m-%d','%d/%m/%Y'):
        try: return datetime.strptime(value,fmt).date()
        except ValueError: pass
    raise ValueError('Ngày phải là YYYY-MM-DD hoặc DD/MM/YYYY.')

def parse_amount(value):
    s=str(value).strip()
    if re.fullmatch(r'\d{1,3}(,\d{3})+',s): s=s.replace(',','')
    elif re.fullmatch(r'\d{1,3}(\.\d{3})+',s): s=s.replace('.','')
    elif not re.fullmatch(r'\d+(\.0+)?',s): raise ValueError('Số tiền VND phải là số nguyên dương.')
    try: n=Decimal(s)
    except InvalidOperation: raise ValueError('Số tiền sai định dạng.')
    if n != n.to_integral_value() or not 0<n<=1_000_000_000_000: raise ValueError('Số tiền ngoài giới hạn.')
    return int(n)

def parse_upload(raw,filename,categories):
    if not raw or len(raw)>5*1024*1024: raise ValueError('Tệp rỗng hoặc vượt 5 MB.')
    if filename.lower().endswith('.csv'):
        df=pd.read_csv(BytesIO(raw),encoding='utf-8-sig',dtype=str,keep_default_na=False)
    elif filename.lower().endswith('.xlsx'):
        df=pd.read_excel(BytesIO(raw),engine='openpyxl',dtype=object,keep_default_na=False)
    else: raise ValueError('Chỉ hỗ trợ CSV hoặc XLSX.')
    df.columns=[str(c).strip().lower() for c in df.columns]
    if df.columns.duplicated().any(): raise ValueError('Tên cột trùng.')
    missing=set(FIELDS)-set(df.columns)
    if missing: raise ValueError('Thiếu cột: '+', '.join(sorted(missing)))
    if len(df)>5000: raise ValueError('Tối đa 5.000 dòng mỗi tệp.')
    lookup={(c['kind'],c['name'].strip().casefold()):c['id'] for c in categories if c['active']}
    rows=[]; errors=[]; warnings=[]; seen=set()
    for i, row in df[FIELDS].iterrows():
        try:
            kind={'thu':'income','chi':'expense','income':'income','expense':'expense'}.get(str(row['type']).strip().casefold())
            if kind is None: raise ValueError('Loại chỉ nhận thu/chi hoặc income/expense.')
            category=lookup.get((kind,str(row['category']).strip().casefold()))
            if category is None: raise ValueError('Danh mục không tồn tại/không đúng loại/đã ngừng sử dụng.')
            method=next((m for m in METHODS if m.casefold()==str(row['payment_method']).strip().casefold()),None)
            if method is None: raise ValueError('Phương thức thanh toán không hợp lệ.')
            item=TransactionIn(transaction_date=parse_date(row['date']),category_id=category,amount=parse_amount(row['amount']),payment_method=method,note=str(row['note']).strip())
            data=item.model_dump(mode='json')
            key=tuple(data.values())
            if key in seen: warnings.append(f'Dòng {i+2}: giống một dòng trước; giữ lại vì có thể là hai giao dịch thật.')
            seen.add(key); rows.append(data)
        except (ValueError,TypeError) as exc: errors.append({'line':i+2,'error':str(exc)})
    if df.empty: errors.append({'line':0,'error':'Không có giao dịch.'})
    return rows,errors,warnings,hashlib.sha256(raw).hexdigest()

def export_frame(df):
    out=df[['transaction_date','kind','category','amount','payment_method','note','origin','import_source']].copy()
    out['transaction_date']=out.transaction_date.dt.strftime('%Y-%m-%d')
    out=out.rename(columns={'transaction_date':'date','kind':'type'})
    return out

def safe_cells(df):
    # Ngăn công thức nguy hiểm khi mở tệp trong Excel.
    return df.map(lambda x: "'"+x if isinstance(x,str) and x.lstrip().startswith(('=','+','-','@','\t','\r')) else x)

def csv_bytes(df): return safe_cells(export_frame(df)).to_csv(index=False).encode('utf-8-sig')

def xlsx_bytes(df,monthly,categories):
    stream=BytesIO()
    with pd.ExcelWriter(stream,engine='openpyxl') as writer:
        safe_cells(export_frame(df)).to_excel(writer,sheet_name='Giao dich',index=False)
        monthly.to_excel(writer,sheet_name='Theo thang',index_label='Thang')
        safe_cells(categories).to_excel(writer,sheet_name='Danh muc chi',index=False)
        for ws in writer.sheets.values():
            ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions
            for column in ws.columns:
                ws.column_dimensions[column[0].column_letter].width=min(55,max(14,max(len(str(c.value or '')) for c in column)+2))
    return stream.getvalue()
