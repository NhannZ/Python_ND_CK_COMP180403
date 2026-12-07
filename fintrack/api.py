from contextlib import asynccontextmanager
from datetime import date
import sqlite3
from fastapi import FastAPI, APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from .db import initialize
from . import repository as repo
from .models import CategoryIn, TransactionIn, BudgetIn, ImportIn, Kind, Origin

@asynccontextmanager
async def lifespan(app):
    initialize()
    yield

app=FastAPI(title='FinTrack API',version='1.0',lifespan=lifespan,description='Ứng dụng cá nhân chạy cục bộ. Không công khai API chưa xác thực.')

@app.exception_handler(repo.BusinessError)
async def business_error(request:Request,exc:repo.BusinessError):
    return JSONResponse(status_code=404 if isinstance(exc,repo.Missing) else 400,content={'detail':str(exc)})

@app.exception_handler(sqlite3.IntegrityError)
async def integrity_error(request:Request,exc:sqlite3.IntegrityError):
    return JSONResponse(status_code=409,content={'detail':'Dữ liệu bị trùng hoặc đang được bản ghi khác sử dụng.'})

@app.exception_handler(sqlite3.OperationalError)
async def db_error(request:Request,exc:sqlite3.OperationalError):
    return JSONResponse(status_code=503,content={'detail':'Không thể truy cập cơ sở dữ liệu. Hãy thử lại hoặc kiểm tra Terminal.'})

@app.get('/health')
def health():
    return {'status':'ok'}

cat=APIRouter(prefix='/categories',tags=['Danh mục'])
@cat.get('')
def read_categories(): return repo.categories()
@cat.post('',status_code=201)
def create_category(model:CategoryIn): return repo.category_write(model)
@cat.put('/{item_id}')
def update_category(item_id:int,model:CategoryIn): return repo.category_write(model,item_id)
@cat.delete('/{item_id}')
def delete_category(item_id:int): return repo.delete('categories',item_id)

trx=APIRouter(prefix='/transactions',tags=['Giao dịch'])
@trx.get('')
def read_transactions(start:date|None=None,end:date|None=None,kind:Kind|None=None,category_id:int|None=None,q:str|None=None,origin:Origin|None=None):
    return repo.list_transactions(start,end,kind,category_id,q,origin)
@trx.get('/{item_id}')
def read_transaction(item_id:int): return repo.get_transaction(item_id)
@trx.post('',status_code=201)
def create_transaction(model:TransactionIn): return repo.write_transaction(model)
@trx.put('/{item_id}')
def update_transaction(item_id:int,model:TransactionIn): return repo.write_transaction(model,item_id)
@trx.delete('/{item_id}')
def delete_transaction(item_id:int): return repo.delete('transactions',item_id)

bud=APIRouter(prefix='/budgets',tags=['Ngân sách'])
@bud.get('')
def read_budgets(month:str|None=None): return repo.list_budgets(month)
@bud.post('',status_code=201)
def create_budget(model:BudgetIn): return repo.write_budget(model)
@bud.put('/{item_id}')
def update_budget(item_id:int,model:BudgetIn): return repo.write_budget(model,item_id)
@bud.delete('/{item_id}')
def delete_budget(item_id:int): return repo.delete('budgets',item_id)

@app.post('/imports',status_code=201,tags=['Nhập tệp'])
def upload_data(model:ImportIn): return repo.import_transactions(model)

for router in (cat,trx,bud): app.include_router(router)
