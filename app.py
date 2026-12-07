"""FinTrack — giao diện Streamlit, chạy bằng python -m streamlit run app.py."""
from datetime import date, timedelta
from pathlib import Path
import pandas as pd
import streamlit as st
from fintrack.client import call, ApiError
from fintrack.models import METHODS
from fintrack.analytics import frame, month_bounds, select_period, summary, timeline, by_category, budget_status, growth
from fintrack.files_io import parse_upload, csv_bytes, xlsx_bytes
from fintrack.reporting import money, html_report
from fintrack.charts import flow, donut

st.set_page_config(page_title='FinTrack | Quản lý chi tiêu',page_icon='💳',layout='wide')
ROOT=Path(__file__).resolve().parent
KINDS={'income':'Thu nhập','expense':'Chi tiêu'}
ORIGINS={'manual':'Nhập tay','file':'File thực tế (người dùng xác nhận)','demo':'DEMO giả lập'}

st.markdown('''<style>
.block-container{padding-top:2.6rem;padding-bottom:2rem;max-width:1320px}
[data-testid="stMetric"]{background:#fff;border:1px solid #dfe8ea;padding:17px 18px;border-radius:12px;box-shadow:0 2px 6px #18324208}
[data-testid="stMetricValue"]{font-size:1.65rem;color:#183242}
[data-testid="stSidebar"]{border-right:1px solid #dfe8ea}
h1,h2,h3{letter-spacing:-.025em} .st-key-brand{padding-bottom:10px}
</style>''',unsafe_allow_html=True)

def title(name,description):
    st.title(name); st.caption(description)

def data():
    rows=call('GET','/transactions')
    df=frame(rows)
    mode=st.session_state.get('source_mode','Thực tế (không gồm DEMO)')
    if mode=='Thực tế (không gồm DEMO)': df=df[df.origin!='demo']
    elif mode=='DEMO giả lập': df=df[df.origin=='demo']
    return df.copy()

def category_list(): return call('GET','/categories')
def category_label(c): return f"{c['name']} · {KINDS[c['kind']]}"+(' (ngừng)' if not c['active'] else '')
def pick_category(cats,key,old=None,expense_only=False):
    opts=[c for c in cats if (c['active'] or c['id']==old) and (not expense_only or c['kind']=='expense')]
    if not opts: st.warning('Chưa có danh mục phù hợp. Hãy tạo ở trang Danh mục.'); return None
    return st.selectbox('Danh mục',opts,index=next((i for i,c in enumerate(opts) if c['id']==old),0),format_func=category_label,key=key)

def flash(message): st.session_state['flash']=message; st.rerun()
def metrics(df):
    s=summary(df); cols=st.columns(4)
    for col,label,value in zip(cols,['Tổng thu','Tổng chi','Thu trừ chi','Tỷ lệ tiết kiệm'],[money(s['income']),money(s['expense']),money(s['net']),'—' if s['saving_rate'] is None else f"{s['saving_rate']:.1f}%"]): col.metric(label,value)
    st.caption(f"{s['count']} giao dịch · Đơn vị VND · Tỷ lệ tiết kiệm = (thu − chi) / thu, không xác định khi thu bằng 0.")

def show_table(df):
    if df.empty: st.info('Không có giao dịch phù hợp.'); return
    table=df[['id','transaction_date','kind','category','amount','payment_method','note','origin','import_source']].copy()
    table['transaction_date']=table.transaction_date.dt.strftime('%d/%m/%Y'); table.kind=table.kind.map(KINDS); table.origin=table.origin.map(ORIGINS)
    table.columns=['ID','Ngày','Loại','Danh mục','Số tiền (VND)','Thanh toán','Ghi chú','Nguồn','Mô tả tệp']
    st.dataframe(table,hide_index=True,use_container_width=True,column_config={'Số tiền (VND)':st.column_config.NumberColumn(format='%d đ')})

def month_pick(key,default=None):
    d=st.date_input('Chọn một ngày trong tháng',default or date.today(),key=key); return d.strftime('%Y-%m')

def date_range(key,default_start=None,default_end=None,max_days=366*5):
    today=date.today(); a,b=st.columns(2)
    start=a.date_input('Từ ngày',default_start or today.replace(day=1),key=key+'a'); end=b.date_input('Đến ngày',default_end or today,key=key+'b')
    if start>end or (end-start).days>max_days: st.warning(f'Khoảng thời gian phải hợp lệ và tối đa {max_days} ngày.'); st.stop()
    return start,end

def chart_category(df):
    c=by_category(df)
    if c.empty: st.info('Chưa có khoản chi trong kỳ.'); return
    st.pyplot(donut(c)); st.dataframe(c.rename(columns={'category':'Danh mục','amount':'Số tiền (VND)','share_pct':'Tỷ trọng (%)'}),hide_index=True,use_container_width=True,column_config={'Tỷ trọng (%)':st.column_config.NumberColumn(format='%.1f%%')})

def budget_cards(df,budgets):
    if not budgets: st.info('Chưa có ngân sách cho tháng này.'); return
    for b in budget_status(df,budgets):
        with st.container(border=True):
            a,c=st.columns([2,1]); a.markdown('**'+b['category'].replace('*','\\*')+'**'); c.write(b['status']); st.progress(min(1.0,b['used_pct']/100),text=f"{money(b['spent'])} / {money(b['limit_amount'])} · {b['used_pct']:.1f}%")
            if b['remaining']<0: st.error('Vượt '+money(-b['remaining']))
            else: st.caption('Còn lại '+money(b['remaining']))

def dashboard():
    title('Tổng quan tài chính','Theo dõi dòng tiền và hạn mức chi tiêu trong một tháng.')
    month=month_pick('dash_month'); start,end=month_bounds(month); df=data(); current=select_period(df,start,end); metrics(current)
    left,right=st.columns([1.25,1])
    with left:
        st.subheader('Thu chi theo ngày'); st.pyplot(flow(timeline(df,start,end)))
    with right:
        st.subheader('Cơ cấu khoản chi'); c=by_category(current)
        if not c.empty: st.pyplot(donut(c))
        else: st.info('Chưa có khoản chi.')
    st.subheader('Ngân sách tháng'); budget_cards(df,call('GET','/budgets',params={'month':month}))
    st.subheader('Giao dịch gần đây'); show_table(current.head(8))

def transaction_form(cats,prefix,old=None):
    old=old or {}; c=pick_category(cats,prefix+'cat',old.get('category_id'))
    if not c: return None,False
    with st.form(prefix+'form'):
        a,b=st.columns(2); dt=a.date_input('Ngày giao dịch',date.fromisoformat(old['transaction_date']) if old else date.today()); amount=b.number_input('Số tiền (VND)',min_value=1,max_value=1_000_000_000_000,value=old.get('amount',50000),step=1000)
        method=st.selectbox('Phương thức thanh toán',METHODS,index=METHODS.index(old.get('payment_method','Tiền mặt')))
        note=st.text_area('Ghi chú',old.get('note',''),max_chars=300); submit=st.form_submit_button('Lưu giao dịch',type='primary')
    return {'transaction_date':dt.isoformat(),'category_id':c['id'],'amount':int(amount),'payment_method':method,'note':note},submit

def add_transaction():
    title('Ghi nhận giao dịch','Thêm một khoản thu hoặc chi thực tế vào cơ sở dữ liệu.')
    st.info('Giao dịch nhập tay được lưu với nguồn manual. Không nhập thông tin tài khoản hoặc nội dung nhạy cảm.')
    cats=category_list(); kind=st.radio('Loại giao dịch',['expense','income'],format_func=KINDS.get,horizontal=True)
    payload,submit=transaction_form([c for c in cats if c['kind']==kind],'new_'+kind)
    if submit:
        call('POST','/transactions',json=payload); flash('Đã lưu giao dịch.')

def transactions():
    title('Quản lý giao dịch','Tìm kiếm, lọc, sắp xếp, chỉnh sửa và xóa theo mã giao dịch.')
    df=data(); cats=category_list(); a,b,c=st.columns(3)
    q=a.text_input('Tìm ghi chú / danh mục / thanh toán'); kind=b.selectbox('Loại',['all','income','expense'],format_func=lambda x:KINDS.get(x,'Tất cả')); cat=c.selectbox('Danh mục',[None]+cats,format_func=lambda x:'Tất cả' if x is None else category_label(x))
    use_dates=st.checkbox('Lọc khoảng ngày')
    if use_dates: start,end=date_range('tx'); df=select_period(df,start,end)
    if q.strip(): df=df[df.apply(lambda r:q.strip().casefold() in (str(r.note)+' '+str(r.category)+' '+str(r.payment_method)).casefold(),axis=1)] if not df.empty else df
    if kind!='all': df=df[df.kind==kind]
    if cat: df=df[df.category_id==cat['id']]
    sort=st.selectbox('Sắp xếp',['Mới nhất','Cũ nhất','Số tiền cao nhất','Số tiền thấp nhất']); field='amount' if 'Số tiền' in sort else 'transaction_date'; df=df.sort_values([field,'id'],ascending=sort in ['Cũ nhất','Số tiền thấp nhất'])
    show_table(df); st.caption(f'{len(df)} giao dịch sau lọc'); st.download_button('Tải danh sách CSV',csv_bytes(df),'giao_dich.csv','text/csv')
    if df.empty: return
    ids=df.id.tolist(); item=st.selectbox('Chọn ID cần thao tác',ids,format_func=lambda x:f"#{x} — {df.loc[df.id==x,'category'].iloc[0]} — {money(df.loc[df.id==x,'amount'].iloc[0])}")
    row=call('GET',f'/transactions/{item}')
    with st.expander('Sửa giao dịch',expanded=False):
        payload,submit=transaction_form(cats,f'edit{item}',row)
        if submit: call('PUT',f'/transactions/{item}',json=payload); flash('Đã cập nhật giao dịch.')
    with st.expander('Xóa giao dịch'):
        agree=st.checkbox(f'Xác nhận xóa vĩnh viễn giao dịch #{item}',key=f'del{item}')
        if st.button('Xóa giao dịch',disabled=not agree,key=f'delb{item}'): call('DELETE',f'/transactions/{item}'); flash('Đã xóa giao dịch.')

def categories_page():
    title('Danh mục thu chi','Tạo danh mục riêng và ngừng sử dụng danh mục cũ mà không mất lịch sử.')
    cats=category_list(); st.dataframe(pd.DataFrame([{'ID':c['id'],'Tên':c['name'],'Loại':KINDS[c['kind']],'Trạng thái':'Đang dùng' if c['active'] else 'Ngừng dùng'} for c in cats]),hide_index=True,use_container_width=True)
    with st.form('catnew'):
        st.subheader('Thêm danh mục'); name=st.text_input('Tên danh mục',max_chars=80); kind=st.selectbox('Loại',['expense','income'],format_func=KINDS.get); submit=st.form_submit_button('Thêm',type='primary')
        if submit: call('POST','/categories',json={'name':name,'kind':kind,'active':True}); flash('Đã thêm danh mục.')
    if not cats: return
    selected=st.selectbox('Chọn danh mục cần sửa',cats,format_func=category_label); ident=selected['id']
    with st.form(f'cate{ident}'):
        name=st.text_input('Tên mới',selected['name'],max_chars=80); kind=st.selectbox('Loại',['expense','income'],index=['expense','income'].index(selected['kind']),format_func=KINDS.get); active=st.checkbox('Đang sử dụng',bool(selected['active'])); submit=st.form_submit_button('Cập nhật')
        if submit: call('PUT',f'/categories/{ident}',json={'name':name,'kind':kind,'active':active}); flash('Đã cập nhật danh mục.')
    agree=st.checkbox('Xác nhận xóa danh mục chưa được sử dụng',key=f'catdel{ident}')
    if st.button('Xóa danh mục',disabled=not agree): call('DELETE',f'/categories/{ident}'); flash('Đã xóa danh mục.')

def budgets_page():
    title('Ngân sách','Đặt hạn mức cho từng danh mục chi theo tháng. Cảnh báo từ 80%.')
    month=month_pick('budmonth'); df=data(); budgets=call('GET','/budgets',params={'month':month}); budget_cards(df,budgets)
    cats=category_list(); c=pick_category(cats,'budcat',expense_only=True)
    if c:
        with st.form('budnew'):
            amount=st.number_input('Hạn mức (VND)',min_value=1,max_value=1_000_000_000_000,value=1000000,step=10000); submit=st.form_submit_button('Tạo ngân sách',type='primary')
            if submit: call('POST','/budgets',json={'category_id':c['id'],'month':month,'limit_amount':int(amount)}); flash('Đã tạo ngân sách.')
    if budgets:
        selected=st.selectbox('Chọn ngân sách để sửa / xóa',budgets,format_func=lambda x:x['category']); ident=selected['id']
        with st.form(f'bude{ident}'):
            amount=st.number_input('Hạn mức mới',min_value=1,max_value=1_000_000_000_000,value=selected['limit_amount'],step=10000); submit=st.form_submit_button('Cập nhật hạn mức')
            if submit: call('PUT',f'/budgets/{ident}',json={'category_id':selected['category_id'],'month':month,'limit_amount':int(amount)}); flash('Đã cập nhật ngân sách.')
        agree=st.checkbox('Xác nhận xóa ngân sách',key=f'bd{ident}')
        if st.button('Xóa ngân sách',disabled=not agree): call('DELETE',f'/budgets/{ident}'); flash('Đã xóa ngân sách.')

def daily():
    title('Thống kê theo ngày','Quan sát thu chi từng ngày, kể cả ngày không có giao dịch.')
    a,b=date_range('day',max_days=366); df=data(); metrics(select_period(df,a,b)); t=timeline(df,a,b); st.pyplot(flow(t)); st.dataframe(t.rename(columns={'income':'Thu','expense':'Chi','net':'Thu trừ chi'}),use_container_width=True)

def monthly():
    title('Thống kê theo tháng','So sánh dòng tiền theo tháng trong khoảng thời gian đã chọn.')
    today=date.today(); a,b=date_range('month',today.replace(month=1,day=1),today); df=data(); metrics(select_period(df,a,b)); t=timeline(df,a,b,True); st.pyplot(flow(t)); st.dataframe(t.rename(columns={'income':'Thu','expense':'Chi','net':'Thu trừ chi'}),use_container_width=True); st.caption('Tháng đầu/cuối chỉ tính các ngày trong khoảng đã chọn.')

def category_analysis():
    title('Phân tích theo danh mục','Cơ cấu chi tiêu chỉ tính khoản chi, không trộn với thu nhập.')
    a,b=date_range('catana'); df=select_period(data(),a,b); metrics(df); chart_category(df)

def trends():
    title('Xu hướng chi tiêu','So sánh tháng đầy đủ và theo dõi xu hướng, không dự báo bằng AI.')
    month=month_pick('trendmonth'); first,end=month_bounds(month); prior=first-timedelta(days=1); prev_first,prev_end=month_bounds(prior.strftime('%Y-%m')); df=data(); cur=summary(select_period(df,first,end)); old=summary(select_period(df,prev_first,prev_end)); delta=growth(cur['expense'],old['expense']); a,b,c=st.columns(3); a.metric('Chi tháng chọn',money(cur['expense'])); b.metric('Chi tháng trước',money(old['expense'])); c.metric('Thay đổi', '—' if delta is None else f'{delta:+.1f}%'); st.caption('Nếu tháng trước bằng 0 thì không tính %; tháng đang diễn ra có thể chưa đủ dữ liệu.')
    begin=(pd.Timestamp(first)-pd.DateOffset(months=5)).date(); t=timeline(df,begin,end,True); st.pyplot(flow(t,line=True)); st.dataframe(t.rename(columns={'income':'Thu','expense':'Chi','net':'Thu trừ chi'}),use_container_width=True)

def reports():
    title('Nhập dữ liệu & báo cáo','Nạp CSV/XLSX có nguồn rõ ràng; tải báo cáo và in bằng trình duyệt.')
    tab1,tab2=st.tabs(['Nhập dữ liệu','Xuất báo cáo'])
    with tab1:
        st.markdown('**1. Chọn nguồn và file**'); st.caption('Cột bắt buộc: date, type, category, amount, payment_method, note. Ngày YYYY-MM-DD hoặc DD/MM/YYYY; số tiền nguyên VND.')
        st.download_button('Tải mẫu CSV trống',(ROOT/'data'/'template.csv').read_bytes(),'template.csv','text/csv'); st.download_button('Tải dữ liệu DEMO giả lập',(ROOT/'data'/'demo.csv').read_bytes(),'demo.csv','text/csv')
        origin=st.radio('Nguồn dữ liệu',['file','demo'],format_func=lambda x:'File thực tế đã ẩn thông tin cá nhân' if x=='file' else 'DEMO giả lập / kiểm thử',horizontal=True)
        source=st.text_input('Mô tả nguồn (không chứa thông tin cá nhân)', 'Bộ dữ liệu giả lập FinTrack' if origin=='demo' else '',max_chars=80,key='source_'+origin)
        uploaded=st.file_uploader('Tệp CSV hoặc XLSX',type=['csv','xlsx'])
        if uploaded:
            try: rows,errors,warnings,digest=parse_upload(uploaded.getvalue(),uploaded.name,category_list())
            except (ValueError,TypeError,OSError,ImportError) as exc: st.error(f'Không đọc được file: {exc}'); rows=[]; errors=[{}]; warnings=[]
            except Exception as exc: st.error(f'File không đúng định dạng: {type(exc).__name__}'); rows=[]; errors=[{}]; warnings=[]
            if uploaded.getvalue()==(ROOT/'data'/'demo.csv').read_bytes() and origin!='demo': st.error('Đây là file DEMO kèm dự án. Hãy chọn nguồn DEMO.'); errors.append({'error':'Sai nhãn nguồn'})
            st.markdown('**2. Kiểm tra trước khi lưu**'); st.write(f'{len(rows)} dòng hợp lệ · {len(errors)} lỗi')
            if rows: st.dataframe(pd.DataFrame(rows),hide_index=True,use_container_width=True)
            if errors: st.dataframe(pd.DataFrame(errors),hide_index=True); st.warning('Sửa tất cả lỗi trước khi nhập. Không tự bỏ dòng.')
            if warnings: st.warning('\n'.join(warnings[:10])+('…' if len(warnings)>10 else ''))
            confirmed=st.checkbox('Tôi đã kiểm tra và xác nhận nguồn dữ liệu chính xác.')
            if st.button('Nhập vào cơ sở dữ liệu',type='primary',disabled=bool(errors) or not rows or not confirmed or not source.strip()):
                result=call('POST','/imports',json={'digest':digest,'source':source.strip(),'origin':origin,'rows':rows}); flash(f"Đã nhập {result['inserted']} giao dịch. Chọn đúng bộ lọc nguồn ở sidebar để xem.")
    with tab2:
        a,b=date_range('report'); df=data(); selected=select_period(df,a,b); metrics(selected); monthly=timeline(df,a,b,True); cats=by_category(selected)
        st.download_button('Tải CSV',csv_bytes(selected),'fintrack.csv','text/csv'); st.download_button('Tải Excel (3 sheet)',xlsx_bytes(selected,monthly,cats),'fintrack.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'); st.download_button('Tải báo cáo HTML để in / lưu PDF',html_report(selected,a,b,st.session_state['source_mode']).encode('utf-8'),'bao_cao_fintrack.html','text/html'); st.caption('Mở tệp HTML vừa tải bằng trình duyệt, bấm In / Lưu PDF. Không gửi báo cáo chứa giao dịch cá nhân lên GitHub.')

with st.sidebar:
    st.markdown('## FinTrack'); st.caption('SỔ THU CHI CÁ NHÂN'); st.divider()
    st.radio('Bộ dữ liệu phân tích',['Thực tế (không gồm DEMO)','DEMO giả lập','Tất cả (có DEMO)'],key='source_mode',help='Mặc định không tính dữ liệu giả lập vào tài chính thực.')
    st.caption('Ngân sách dùng chung theo tháng; mức đã chi phụ thuộc bộ dữ liệu đang chọn.')
    st.divider(); st.caption('COMP1804 · Python / Streamlit / SQLite')

pages={'Quản lý':[st.Page(dashboard,title='01 · Tổng quan',icon=':material/dashboard:',default=True),st.Page(add_transaction,title='02 · Ghi nhận giao dịch',icon=':material/add_circle:'),st.Page(transactions,title='03 · Quản lý giao dịch',icon=':material/receipt_long:'),st.Page(categories_page,title='04 · Danh mục',icon=':material/category:'),st.Page(budgets_page,title='05 · Ngân sách',icon=':material/wallet:')], 'Phân tích & báo cáo':[st.Page(daily,title='06 · Theo ngày',icon=':material/calendar_today:'),st.Page(monthly,title='07 · Theo tháng',icon=':material/calendar_month:'),st.Page(category_analysis,title='08 · Theo danh mục',icon=':material/pie_chart:'),st.Page(trends,title='09 · Xu hướng',icon=':material/trending_up:'),st.Page(reports,title='10 · Dữ liệu & báo cáo',icon=':material/file_download:')]}
page=st.navigation(pages)
if 'flash' in st.session_state: st.success(st.session_state.pop('flash'))
if st.session_state['source_mode']!='Thực tế (không gồm DEMO)': st.warning('Đang xem dữ liệu có yếu tố DEMO. Không dùng kết quả này làm số liệu tài chính thực tế.')
try:
    call('GET','/health'); page.run()
except ApiError as exc:
    st.error(str(exc)); st.code(r'.\.venv\Scripts\python.exe -m uvicorn fintrack.api:app --host 127.0.0.1 --port 8000',language='powershell'); st.caption('Mở một Terminal khác để chạy API, sau đó tải lại trang.')
