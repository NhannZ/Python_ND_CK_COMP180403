from datetime import date
from typing import Literal, Annotated
from pydantic import BaseModel, Field, StringConstraints, field_validator
import re

Kind = Literal['income', 'expense']
Origin = Literal['manual','file','demo']
Money = Annotated[int, Field(strict=True, gt=0, le=1_000_000_000_000)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
METHODS = ('Tiền mặt','Chuyển khoản','Thẻ','Ví điện tử','Khác')

class CategoryIn(BaseModel):
    name: Name
    kind: Kind
    active: bool = True

class TransactionIn(BaseModel):
    transaction_date: date
    category_id: int = Field(gt=0)
    amount: Money
    payment_method: Literal['Tiền mặt','Chuyển khoản','Thẻ','Ví điện tử','Khác']
    note: str = Field(default='', max_length=300)

    @field_validator('note')
    @classmethod
    def clean_note(cls, value):
        return value.strip()

class BudgetIn(BaseModel):
    category_id: int = Field(gt=0)
    month: str
    limit_amount: Money

    @field_validator('month')
    @classmethod
    def valid_month(cls, value):
        if not re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])', value):
            raise ValueError('Tháng phải có dạng YYYY-MM')
        date.fromisoformat(value + '-01')
        return value

class ImportIn(BaseModel):
    digest: str = Field(pattern=r'^[a-f0-9]{64}$')
    source: Name
    origin: Literal['file','demo']
    rows: list[TransactionIn] = Field(min_length=1,max_length=5000)
