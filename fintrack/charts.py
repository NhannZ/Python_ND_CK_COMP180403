"""Biểu đồ matplotlib: so sánh theo ngày/tháng và tỷ trọng theo danh mục."""
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

COLORS=['#147D73','#487CA7','#D7A34E','#9B83B7','#7EAFB4','#D78172','#677889','#9DAE63']
def axes():
    fig=Figure(figsize=(9,3.6),layout='constrained',facecolor='white')
    ax=fig.subplots(); ax.spines[['top','right']].set_visible(False); ax.grid(axis='y',alpha=.18); ax.set_axisbelow(True)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x,pos:f'{x/1e6:g} tr'))
    return fig,ax

def flow(data,line=False):
    fig,ax=axes(); x=list(range(len(data)))
    if line:
        ax.plot(x,data.income,color=COLORS[0],marker='o',label='Thu nhập'); ax.plot(x,data.expense,color=COLORS[5],marker='o',label='Chi tiêu')
    else:
        ax.bar([i-.19 for i in x],data.income,width=.38,color=COLORS[0],label='Thu nhập'); ax.bar([i+.19 for i in x],data.expense,width=.38,color=COLORS[5],label='Chi tiêu')
    step=max(1,(len(x)+9)//10); ax.set_xticks(x[::step],list(data.index)[::step],rotation=30,ha='right'); ax.set_ylabel('VND'); ax.legend(frameon=False)
    return fig

def donut(data):
    fig=Figure(figsize=(7,4),layout='constrained',facecolor='white'); ax=fig.subplots()
    ax.pie(data.amount,colors=[COLORS[i%len(COLORS)] for i in range(len(data))],startangle=90,wedgeprops={'width':.36,'edgecolor':'white'},autopct=lambda x:f'{x:.0f}%' if x>=4 else '',pctdistance=.82)
    ax.text(0,0,f'{data.amount.sum()/1e6:.2f}\ntriệu VND',ha='center',va='center',fontsize=14)
    ax.legend(data.category,loc='center left',bbox_to_anchor=(.95,.5),frameon=False,fontsize=9)
    return fig
