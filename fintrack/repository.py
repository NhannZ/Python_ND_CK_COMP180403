"""SQL có tham số: tránh ghép chuỗi từ dữ liệu người dùng vào câu truy vấn."""
from .db import connect

class BusinessError(ValueError):
    pass

class Missing(BusinessError):
    pass

SELECT_TX = '''SELECT t.*, c.name AS category, c.kind, i.source AS import_source FROM transactions t
               JOIN categories c ON c.id=t.category_id LEFT JOIN imports i ON i.id=t.import_id'''

def one(conn, query, args=()):
    row = conn.execute(query,args).fetchone()
    if row is None:
        raise Missing('Không tìm thấy bản ghi.')
    return dict(row)

def all_rows(conn, query, args=()):
    return [dict(row) for row in conn.execute(query,args).fetchall()]

def categories():
    with connect() as conn:
        return all_rows(conn,'SELECT * FROM categories ORDER BY kind,name')

def category_write(model, item_id=None):
    with connect() as conn:
        # SQLite NOCASE chỉ hỗ trợ ASCII; kiểm tra thêm bằng Unicode casefold.
        for c in conn.execute('SELECT id,name,kind FROM categories'):
            if c['id'] != item_id and c['kind']==model.kind and c['name'].casefold()==model.name.casefold():
                raise BusinessError('Tên danh mục đã tồn tại trong cùng loại.')
        # Không đổi loại của danh mục đã được sử dụng, tránh đảo lịch sử thu/chi.
        if item_id is None:
            cur=conn.execute('INSERT INTO categories(name,kind,active) VALUES (?,?,?)', (model.name,model.kind,model.active))
            item_id=cur.lastrowid
        else:
            old=one(conn,'SELECT * FROM categories WHERE id=?',(item_id,))
            if old['kind'] != model.kind:
                used=conn.execute('SELECT 1 FROM transactions WHERE category_id=? UNION SELECT 1 FROM budgets WHERE category_id=?',(item_id,item_id)).fetchone()
                if used: raise BusinessError('Không thể đổi loại của danh mục đã được sử dụng.')
            conn.execute('UPDATE categories SET name=?,kind=?,active=? WHERE id=?',(model.name,model.kind,model.active,item_id))
        return one(conn,'SELECT * FROM categories WHERE id=?',(item_id,))

def delete(table,item_id):
    if table not in ('categories','transactions','budgets'): raise ValueError('Bảng không hợp lệ')
    with connect() as conn:
        cur=conn.execute(f'DELETE FROM {table} WHERE id=?',(item_id,))
        if cur.rowcount != 1: raise Missing('Không tìm thấy bản ghi.')
        return {'success':True}

def check_category(conn, category_id, existing=None, expense_only=False):
    c=one(conn,'SELECT * FROM categories WHERE id=?',(category_id,))
    if not c['active'] and category_id != existing: raise BusinessError('Danh mục đã ngừng sử dụng.')
    if expense_only and c['kind'] != 'expense': raise BusinessError('Chỉ đặt ngân sách cho danh mục chi.')

def list_transactions(start=None,end=None,kind=None,category_id=None,q=None,origin=None):
    conditions=[]; args=[]
    for val,sql in [(start,'t.transaction_date>=?'),(end,'t.transaction_date<=?'),(kind,'c.kind=?'),(category_id,'c.id=?'),(origin,'t.origin=?')]:
        if val is not None:
            conditions.append(sql); args.append(val if isinstance(val,int) else str(val))
    if start and end and start>end: raise BusinessError('Ngày bắt đầu phải trước hoặc bằng ngày kết thúc.')
    with connect() as conn:
        rows=all_rows(conn,SELECT_TX+(' WHERE '+' AND '.join(conditions) if conditions else '')+' ORDER BY t.transaction_date DESC,t.id DESC',args)
    # casefold() hỗ trợ chữ Việt tốt hơn SQLite NOCASE.
    if q and q.strip():
        key=q.strip().casefold()
        rows=[r for r in rows if key in (r['note']+' '+r['category']+' '+r['payment_method']).casefold()]
    return rows

def get_transaction(item_id):
    with connect() as conn:
        return one(conn,SELECT_TX+' WHERE t.id=?',(item_id,))

def insert_tx(conn, model, origin='manual', import_id=None):
    check_category(conn,model.category_id)
    cur=conn.execute('INSERT INTO transactions(transaction_date,category_id,amount,payment_method,note,origin,import_id) VALUES (?,?,?,?,?,?,?)',
        (model.transaction_date.isoformat(),model.category_id,model.amount,model.payment_method,model.note,origin,import_id))
    return cur.lastrowid

def write_transaction(model,item_id=None):
    with connect() as conn:
        if item_id is None:
            item_id=insert_tx(conn,model)
        else:
            old=one(conn,'SELECT * FROM transactions WHERE id=?',(item_id,))
            check_category(conn,model.category_id,old['category_id'])
            conn.execute('UPDATE transactions SET transaction_date=?,category_id=?,amount=?,payment_method=?,note=?,updated_at=CURRENT_TIMESTAMP WHERE id=?',
                (model.transaction_date.isoformat(),model.category_id,model.amount,model.payment_method,model.note,item_id))
        return one(conn,SELECT_TX+' WHERE t.id=?',(item_id,))

def list_budgets(month=None):
    with connect() as conn:
        sql='SELECT b.*,c.name AS category FROM budgets b JOIN categories c ON c.id=b.category_id'
        return all_rows(conn,sql+(' WHERE b.month=?' if month else '')+' ORDER BY b.month DESC,c.name',(month,) if month else ())

def write_budget(model,item_id=None):
    with connect() as conn:
        old=one(conn,'SELECT * FROM budgets WHERE id=?',(item_id,)) if item_id is not None else None
        check_category(conn,model.category_id,old['category_id'] if old else None,expense_only=True)
        if item_id is None:
            cur=conn.execute('INSERT INTO budgets(category_id,month,limit_amount) VALUES (?,?,?)',(model.category_id,model.month,model.limit_amount)); item_id=cur.lastrowid
        else:
            conn.execute('UPDATE budgets SET category_id=?,month=?,limit_amount=? WHERE id=?',(model.category_id,model.month,model.limit_amount,item_id))
        return one(conn,'SELECT * FROM budgets WHERE id=?',(item_id,))

def import_transactions(model):
    # Một transaction SQL cho cả lô: lỗi một dòng => rollback cả lô.
    with connect() as conn:
        if conn.execute('SELECT 1 FROM imports WHERE digest=?',(model.digest,)).fetchone():
            raise BusinessError('Tệp này đã được nhập trước đó. Không nhập lại để tránh trùng.')
        cur=conn.execute('INSERT INTO imports(digest,source) VALUES (?,?)',(model.digest,model.source))
        for row in model.rows:
            insert_tx(conn,row,model.origin,cur.lastrowid)
        return {'inserted':len(model.rows),'import_id':cur.lastrowid}
