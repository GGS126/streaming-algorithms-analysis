"""Generate Korean report from REAL MovieLens 1M measurements only."""
import argparse
import csv
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer, PageBreak, Image, KeepTogether

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'results'
with (OUT/'overview.json').open(encoding='utf-8') as f:
    meta = json.load(f)
if meta['dataset'] != 'MovieLens 1M, GroupLens official' or meta['processed_records'] != 1000209:
    raise SystemExit('실제 MovieLens 1M 1,000,209건 결과가 아닙니다. python main.py를 먼저 실행하세요.')
def load(name):
    with (OUT/name).open(encoding='utf-8-sig', newline='') as f: return list(csv.DictReader(f))
bloom = load('bloom_results.csv')
cms = load('cms_results.csv')
# Windows와 Linux 모두에서 실제 존재하는 한글 글꼴을 찾아 사용합니다.
font_candidates = [
    ('C:/Windows/Fonts/malgun.ttf', 'C:/Windows/Fonts/malgunbd.ttf'),
    ('/usr/share/fonts/truetype/nanum/NanumGothic.ttf',
     '/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf'),
]
found_fonts = next(((regular, bold) for regular, bold in font_candidates
                    if Path(regular).is_file() and Path(bold).is_file()), None)
if found_fonts is None:
    raise SystemExit('한글 글꼴을 찾을 수 없습니다. Windows 맑은 고딕 또는 Linux 나눔고딕이 필요합니다.')
font, bold = found_fonts
font_manager.fontManager.addfont(font)
plt.rcParams['font.family'] = font_manager.FontProperties(fname=font).get_name()
pdfmetrics.registerFont(TTFont('Nanum', font))
pdfmetrics.registerFont(TTFont('NanumBold', bold))
pdfmetrics.registerFontFamily('Nanum', normal='Nanum', bold='NanumBold')
navy=colors.HexColor('#293d51'); subtle=colors.HexColor('#e9eef2')
styles={
 'title':ParagraphStyle('t',fontName='NanumBold',fontSize=17,leading=25,textColor=navy,spaceAfter=12),
 'h':ParagraphStyle('h',fontName='NanumBold',fontSize=12,leading=17,textColor=navy,spaceBefore=13,spaceAfter=8),
 'sub':ParagraphStyle('sub',fontName='NanumBold',fontSize=10,leading=16,textColor=navy,spaceBefore=8,spaceAfter=5),
 'text':ParagraphStyle('text',fontName='Nanum',fontSize=9.5,leading=17,spaceAfter=9),
 'small':ParagraphStyle('small',fontName='Nanum',fontSize=8.2,leading=13,spaceAfter=8),
 'cell':ParagraphStyle('cell',fontName='Nanum',fontSize=8,leading=11),
 'th':ParagraphStyle('th',fontName='NanumBold',fontSize=8,leading=11,textColor=navy),
}

def p(text,typ='text'):return Paragraph(text,styles[typ])
def table(headers,rows,widths=None):
    data=[[p(str(x),'th') for x in headers]]+[[p(str(x),'cell') for x in row] for row in rows]
    t=Table(data,colWidths=widths,hAlign='LEFT',repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),subtle),('LINEBELOW',(0,0),(-1,0),.7,colors.HexColor('#82929f')),('LINEBELOW',(0,1),(-1,-1),.25,colors.HexColor('#d4dfe7')),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7)]))
    return t

def fig(name,xlabels,ys,ylab):
    plt.figure(figsize=(7.4,3.0))
    plt.bar(range(len(ys)),ys,color='#467fa6')
    plt.xticks(range(len(ys)),xlabels,fontsize=8)
    plt.ylabel(ylab)
    plt.grid(axis='y',alpha=.2)
    plt.tight_layout()
    file=OUT/name
    plt.savefig(file,dpi=180)
    plt.close()
    return Image(str(file),width=165*mm,height=67*mm)

def kb(n): return f'{int(n)/1024:.1f} KB'
def sec(n):return f'{float(n):.2f}초'

args=argparse.ArgumentParser();args.add_argument('--github-url',default='GitHub 주소는 저장소 업로드 후 추가');a=args.parse_args()
path=ROOT/'2226448_김규성_빅데이터분석_스트리밍알고리즘_보고서.pdf'
doc=SimpleDocTemplate(str(path),pagesize=A4,leftMargin=23*mm,rightMargin=23*mm,topMargin=25*mm,bottomMargin=22*mm)
story=[]
story.extend([p('스트리밍 알고리즘 2종 구현 및 성능 비교','title'),p('2226448 김규성 - 빅데이터분석 과제 보고'),p('1. 데이터셋 소개','h'),p('이번 과제에서는 MovieLens 1M 데이터를 사용했습니다. 영화에 평점을 남긴 기록이 한 줄씩 저장되어 있어 스트리밍 방식으로 처리하기 좋다고 생각했습니다. 원본 파일을 한 번에 DataFrame으로 읽지 않고 한 줄씩 읽도록 코드를 작성했습니다.'),p(f"전체 평점 기록은 <b>{meta['processed_records']:,}건</b>이며, 이번 실행에서 등장한 영화는 <b>{meta['unique_movies']:,}개</b>였습니다. 데이터 형식은 UserID, MovieID, Rating, Timestamp 순서입니다."),table(['컬럼','의미'],[['UserID','평점을 남긴 사용자 번호'],['MovieID','영화 번호'],['Rating','사용자가 남긴 평점(1~5)'],['Timestamp','평점을 남긴 시각']],[40*mm,121*mm]),Spacer(1,6*mm),p('자료 출처: https://files.grouplens.org/datasets/movielens/ml-1m.zip','small'),p('코드: '+a.github_url,'small'),p('2. 선택한 알고리즘','h'),p('<b>Bloom Filter:</b> 사용자와 영화 번호를 묶어 “이미 평점을 남긴 기록이 있는가?”를 빠르게 확인합니다. 비트 배열을 사용해 메모리를 적게 쓰지만, 없는 기록을 있다고 판단하는 경우가 생길 수 있습니다.'),p('<b>Count-Min Sketch:</b> 영화별 평점이 몇 번 나왔는지 대략적으로 계산합니다. 작은 숫자 배열에 횟수를 누적하며 충돌 때문에 실제보다 크게 추정할 수 있습니다.'),p('두 알고리즘은 목적이 달라서 오류율을 직접 한 숫자로 비교하지 않고, 각각의 정확도와 메모리 변화를 살펴봤습니다.')])
story.append(PageBreak())
story.extend([p('3. 구현 방법과 실험 환경','h'),p('Bloom Filter는 비트 배열(bytearray)을 만들고 해시값에 해당하는 위치를 1로 표시했습니다. 조회할 때는 그 위치가 모두 1인지 확인했습니다. Count-Min Sketch는 depth개 행과 width개 칸을 가진 배열을 사용하고, 각 행에서 해당 영화의 칸에 1을 더했습니다. 조회할 때는 각 행 값 중 최솟값을 사용했습니다.'),p(f"Python {meta['python_version']}에서 구현했으며, 동일한 데이터를 사용하고 random seed는 42로 고정했습니다. 처리 시간은 perf_counter를 사용했고, 메모리는 자료구조의 크기를 sys.getsizeof로 측정했습니다. 이 메모리 수치는 PC 전체 메모리 사용량이 아니라 자료구조의 대략적인 크기입니다."),p('4. 실험 설정','h'),table(['구분','기준 데이터','변경한 파라미터'],[['Bloom Filter','처음 200,000개 평점의 사용자-영화 쌍','비트 수: 100만·200만·400만, 해시: 3·5'],['Count-Min Sketch','전체 1,000,209개 평점의 영화 번호','width: 128·512·2048, depth: 3·5']],[32*mm,58*mm,71*mm]),Spacer(1,7*mm),p('5. 정확한 결과(Ground Truth) 계산','h'),p(f"Bloom Filter는 처음 {meta['bloom_inserted_event_count']:,}개 평점에서 실제 사용자-영화 쌍을 set에 모아 정확한 포함 여부를 확인했습니다. 서로 다른 쌍은 {meta['distinct_inserted_pairs']:,}개였습니다. 실제 포함된 5,000개와 포함되지 않은 5,000개를 같은 조건으로 검사했습니다."),p(f"Count-Min Sketch는 영화별 실제 등장 횟수를 별도의 dictionary로 집계했습니다. 이 값과 추정값의 차이로 평균 절대오차(MAE), 평균 상대오차 및 정확히 맞은 비율을 구했습니다."),p('주의: 정확한 set과 dictionary는 비교를 위해 사용한 자료구조이며, Bloom Filter와 Count-Min Sketch 자체는 전체 기록을 저장하지 않습니다.'),p('6. 정확도 비교 - Bloom Filter','h'),table(['비트 수','해시','False Positive','FPR','False Negative'],[[f"{int(x['bits']):,}",x['hashes'],x['false_positive_count'],f"{float(x['false_positive_rate'])*100:.2f}%",x['false_negative_count']] for x in bloom],[36*mm,19*mm,38*mm,30*mm,38*mm])])
story.append(PageBreak())
story.extend([p('7. 정확도 비교 - Count-Min Sketch','h'),table(['width','depth','MAE (횟수)','평균 상대오차','정확 일치'],[[x['width'],x['depth'],f"{float(x['mae']):.2f}",f"{float(x['mean_relative_error'])*100:.2f}%",f"{float(x['exact_ratio'])*100:.2f}%"] for x in cms],[25*mm,25*mm,38*mm,39*mm,34*mm]),Spacer(1,6*mm),fig('cms_error.png',[f"{x['width']}×{x['depth']}" for x in cms],[float(x['mae']) for x in cms],'MAE (회)'),p('width와 depth를 늘리면 충돌이 줄어들 가능성이 있지만, 배열 크기도 함께 늘어납니다. 이번 데이터에서 실제 변화가 어떠했는지는 위 결과로 확인했습니다.'),p('8. 메모리 사용량 비교','h'),table(['Bloom 설정','메모리','CMS 설정','메모리'],[[f"{b['bits']} / k={b['hashes']}",kb(b['memory_bytes']),f"{c['width']}×{c['depth']}",kb(c['memory_bytes'])] for b,c in zip(bloom,cms)],[51*mm,29*mm,51*mm,30*mm]),p(f"검증용 set의 대략적 크기는 {kb(meta['truth_set_approx_bytes'])}, 영화별 정확한 dictionary의 대략적 크기는 {kb(meta['truth_dictionary_approx_bytes'])}였습니다. 다만 set은 일부 평점의 포함 여부를, dictionary는 영화별 횟수를 저장하기 때문에 목적과 저장하는 정보량이 다릅니다.")])
story.append(PageBreak())
story.extend([p('9. 처리시간 및 처리량 비교','h'),table(['Bloom 설정','갱신 시간','초당 처리량'],[[f"{int(x['bits']):,}비트, k={x['hashes']}",sec(x['update_seconds']),f"{int(x['updates_per_second']):,}건/초"] for x in bloom],[69*mm,41*mm,51*mm]),Spacer(1,5*mm),table(['Count-Min Sketch 설정','갱신 시간','초당 처리량'],[[f"width={x['width']}, depth={x['depth']}",sec(x['update_seconds']),f"{int(x['updates_per_second']):,}건/초"] for x in cms],[69*mm,41*mm,51*mm]),Spacer(1,4*mm),p('두 알고리즘은 적용한 입력 건수도 다르므로 위 시간 숫자를 그대로 서로 비교하면 안 됩니다. 같은 알고리즘 안에서 파라미터별로 비교했습니다. 시간 측정 코드 자체의 비용도 들어 있어서 PC마다 차이가 발생할 수 있습니다.'),p('10. 정확도·메모리·시간 트레이드오프','h'),fig('bloom_fpr.png',[f"{int(x['bits'])//1000000}M/k{x['hashes']}" for x in bloom],[float(x['false_positive_rate'])*100 for x in bloom],'FPR (%)'),p('Bloom Filter의 비트 수를 늘리면 일반적으로 오탐률이 내려가는 대신 메모리가 늘어납니다. 해시 개수를 늘리면 계산할 작업도 늘어나므로 언제나 무조건 좋은 것은 아닙니다.')])
story.append(PageBreak())
best_bloom=min(bloom,key=lambda x:(float(x['false_positive_rate']),int(x['memory_bytes'])))
best_cms=min(cms,key=lambda x:(float(x['mae']),int(x['memory_bytes'])))
story.extend([p('11. 알고리즘별 장단점과 최종 결론','h'),p('① 정확도와 메모리 사이에는 어떤 trade-off가 있었는가?','sub'),p(f"Bloom Filter는 이번 실험에서 {int(best_bloom['bits']):,}비트, 해시 {best_bloom['hashes']}개 설정의 오탐률이 {float(best_bloom['false_positive_rate'])*100:.2f}%였습니다. 하지만 정확도를 위해 큰 배열을 사용하면 그만큼 메모리를 더 사용합니다. Count-Min Sketch도 width와 depth를 늘린 설정에서 정확도가 달라지는 대신 저장 공간이 증가했습니다."),p('② 파라미터 증가가 항상 성능 향상으로 이어졌는가?','sub'),p('정확도만 좋아질 수는 있지만 메모리나 처리시간까지 같이 좋아지는 것은 아니었습니다. 또한 실제로는 오탐률이 이미 매우 낮아 파라미터를 늘려도 차이가 잘 보이지 않는 설정이 있었습니다.'),p('③ 어떤 알고리즘이 가장 실용적인가?','sub'),p('하나를 무조건 고르기보다는 어떤 결과가 필요한지가 중요하다고 생각했습니다. 중복 기록을 빠르게 확인하려면 Bloom Filter가 적합하고, 인기 영화처럼 항목별 등장 횟수를 확인하려면 Count-Min Sketch가 더 알맞았습니다.'),p('④ 실제 서비스 로그에 적용한다면 무엇을 선택할 것인가?','sub'),p('영화 서비스에서 가장 많이 조회된 영화를 빠르게 확인하는 목적이라면 Count-Min Sketch를 선택하겠습니다. 로그가 계속 들어와도 전체 기록을 저장하지 않고 횟수를 추정할 수 있기 때문입니다. 반대로 특정 사용자-영화 기록을 이미 확인했는지 검사하는 서비스라면 Bloom Filter가 좋겠습니다.'),p('이번 실습에서는 알고리즘 자체를 직접 작성해 보고 set, dictionary와 비교했습니다. 같은 알고리즘에서도 설정에 따라 결과가 달라졌으며, 어느 한 수치만 볼 것이 아니라 정확도·메모리·처리시간을 같이 살펴봐야 한다는 점을 알게 되었습니다.'),Spacer(1,4*mm),p('자료 출처: GroupLens, MovieLens 1M / https://grouplens.org/datasets/movielens/1m/','small')])
def footer(canvas,doc):
 canvas.saveState();w,h=A4
 canvas.setStrokeColor(colors.HexColor('#d4dce3'));canvas.line(23*mm,19*mm,w-23*mm,19*mm)
 canvas.setFont('Nanum',8);canvas.setFillColor(colors.grey)
 canvas.drawString(23*mm,15*mm,'빅데이터분석 - 스트리밍 알고리즘 과제');canvas.drawRightString(w-23*mm,15*mm,str(doc.page));canvas.restoreState()
doc.build(story,onFirstPage=footer,onLaterPages=footer)
print(path)
