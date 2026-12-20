import re,json,collections,glob,os,sys
D=sys.argv[2] if len(sys.argv)>2 else 'api'
M={'식품명':'foodNm','식품대분류명':'foodLv3Nm','대표식품명':'foodLv4Nm','식품중분류명':'foodLv5Nm','식품소분류명':'foodLv6Nm',
 '제조사명':'mfrNm','수입업체명':'imptNm','유통업체명':'distNm','영양성분함량기준량':'nutConSrtrQua','식품중량':'foodSize',
 '에너지(kcal)':'enerc','당류(g)':'sugar','탄수화물(g)':'chocdf','단백질(g)':'prot','지방(g)':'fatce','포화지방산(g)':'fasat','나트륨(mg)':'nat','데이터기준일자':'crtrYmd','데이터생성일자':'crtYmd'}
rows=[]
for fn in sorted(glob.glob(D+'/p*.json')):
    for it in json.load(open(fn,encoding='utf-8')):
        rows.append({k:str(it.get(v) or '') for k,v in M.items()})
# 최신 데이터가 먼저 오도록(같은 이름이면 최근 생성분 사용)
rows.sort(key=lambda x:x['데이터생성일자'],reverse=True)
def fl(v):
    try:return float(v.replace(',',''))
    except:return None
STORE=[('cu','비지에프|BGF'),('gs','지에스리테일|GS리테일|GS 리테일'),('se','코리아세븐|세븐일레븐'),('e24','이마트24|이마트 24')]
READY=re.compile(r'삼각김밥|김밥|도시락|샌드위치|주먹밥|버거|핫도그|덮밥|컵밥')
BULK=re.compile(r'업소용|원액|시럽|농축|베이스|소스|분말|파우더|가루|\d+\s*kg|대용량|퓨레|퓌레|코팅')
out=[];seen=set();cat=collections.Counter()
for x in rows:
    t=x['제조사명']+' '+x['유통업체명']
    b=None
    for k,pat in STORE:
        if re.search(pat,t,re.I):b=k
    big=x['식품대분류명'];small=x['식품소분류명'];rep=x['대표식품명'];name=x['식품명'].strip()
    if not name:continue
    if not b:
        ok=big in('음료류','유가공품류','빙과류','코코아가공품류 또는 초콜릿류','특수영양식품') or (big=='과자류·빵류 또는 떡류' and re.search('과자|캔디|추잉껌|젤리|스낵',small+rep)) or (big=='즉석식품류' and READY.search(name+rep))
        if not ok or BULK.search(name):continue
        if big=='특수영양식품' and not re.search('음료|프로틴|단백질|바|쉐이크',name+rep):continue
        b='db'
    sg=fl(x['당류(g)']);kc=fl(x['에너지(kcal)'])
    if sg is None or kc is None:continue
    key=(b,name)
    if key in seen:continue
    seen.add(key)
    base=x['영양성분함량기준량'];bu='ml' if 'ml' in base.lower() else 'g'
    wm=re.match(r'([0-9.,]+)\s*(ml|g|mL|L|kg)',x['식품중량'].strip());w=None;wu=None
    if wm:
        w=fl(wm.group(1));wu=wm.group(2).lower()
        if w is not None and wu=='l':w*=1000;wu='ml'
        if w is not None and wu=='kg':w*=1000;wu='g'
    def sc(v,f):
        v=fl(v);return None if v is None else round(v*f,1)
    if w and 0<w<=600:
        f=w/100;s=f"{int(w) if w==int(w) else w}{wu} 1개"
        nt=f"100{bu}당 당류 {fl(x['당류(g)'])}g"
    else:
        f=1;s=f"100{bu}당"
        nt=(f"제품 전체 {x['식품중량']}" if x['식품중량'] else '')
    k='d' if bu=='ml' else 'f'
    mk=x['제조사명'] if x['제조사명'] not in('','해당없음') else (x['수입업체명'] if x['수입업체명'] not in('','해당없음') else '')
    r=[b,k,name,s,sc(x['당류(g)'],f),sc(x['탄수화물(g)'],f),sc(x['에너지(kcal)'],f),sc(x['단백질(g)'],f),sc(x['지방(g)'],f),sc(x['포화지방산(g)'],f),sc(x['나트륨(mg)'],f),mk,nt,x['데이터기준일자'],'']
    r=[int(v) if isinstance(v,float) and v==int(v) else v for v in r]
    why=[]
    if r[4] is not None and r[6] is not None and r[4]*4>r[6]*1.1+8:why.append('당류에서 나오는 열량이 전체 열량보다 많아요')
    if r[4] is not None and r[5] is not None and r[4]>r[5]+0.5:why.append('당류가 탄수화물보다 많아요')
    r[14]=' · '.join(why)
    out.append(r);cat[(b,big)]+=1
out.sort(key=lambda r:(r[0]!='db',r[2]))
print('rows',len(rows),'kept',len(out));print(collections.Counter(o[0] for o in out));print(cat.most_common(12));print('odd',sum(1 for o in out if o[14]))
dst=sys.argv[1]  # 폴더
def w(fn,rs):
    with open(os.path.join(dst,fn),'w',encoding='utf-8') as fp:
        fp.write('[\n'+',\n'.join(json.dumps(r,ensure_ascii=False,separators=(',',':')) for r in rs)+'\n]\n')
dbr=[r for r in out if r[0]=='db'];st=[r for r in out if r[0]!='db']
w('db.json',dbr);w('foods.json',st)
mb=os.path.getsize(os.path.join(dst,'db.json'))/1048576
meta={'DBN':len(dbr),'DBZ':sum(1 for r in dbr if r[4] is not None and r[4]<=0.5),'DBMB':round(mb,1),'store':len(st)}
print(json.dumps(meta))
json.dump(meta,open(os.path.join(dst,'meta.json'),'w'))
