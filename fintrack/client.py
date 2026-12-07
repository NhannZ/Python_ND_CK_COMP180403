"""Streamlit là client HTTP, không ghi DB trực tiếp."""
import os
import requests

class ApiError(RuntimeError): pass

def call(method,path,**kwargs):
    base=os.getenv('FINTRACK_API','http://127.0.0.1:8000').rstrip('/')
    try:
        response=requests.request(method,base+path,timeout=15,**kwargs)
        if not response.ok:
            try: detail=response.json().get('detail',response.text)
            except ValueError: detail=response.text
            if isinstance(detail,list): detail='; '.join(str(x.get('msg','Dữ liệu không hợp lệ')) for x in detail)
            raise ApiError(f'HTTP {response.status_code}: {detail}')
        return response.json()
    except requests.RequestException as exc:
        raise ApiError('Không kết nối được API. Kiểm tra Terminal FastAPI và cổng 8000.') from exc
    except ValueError as exc:
        raise ApiError('API trả về dữ liệu không đúng định dạng.') from exc
