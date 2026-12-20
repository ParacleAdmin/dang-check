import json, subprocess, sys, os, time, concurrent.futures as cf
D=sys.argv[2] if len(sys.argv)>2 else 'api'
K=os.environ['DATA_GO_KR_KEY']
N=1000; TOTAL=int(sys.argv[1]); pages=range(1,(TOTAL+N-1)//N+1)
def get(p):
    fn=f'{D}/p{p:04d}.json'
    if os.path.exists(fn): return p,'cached'
    for t in range(6):
        r=subprocess.run(['curl','-s','-m','120','-G','https://api.data.go.kr/openapi/tn_pubr_public_nutri_process_info_api',
            '--data-urlencode',f'serviceKey={K}','-d',f'pageNo={p}','-d',f'numOfRows={N}','-d','type=json'],capture_output=True)
        try:
            j=json.loads(r.stdout); it=j['body']['items']['item'] if j['body']['items'] else []
            if j['header']['resultCode']!='00': raise ValueError(j['header'])
            json.dump(it,open(fn,'w',encoding='utf-8'),ensure_ascii=False); return p,len(it)
        except Exception as e:
            err=str(e)[:200]; time.sleep(3*(t+1))
    return p,'FAIL '+err
with cf.ThreadPoolExecutor(4) as ex:
    for p,res in ex.map(get,pages):
        if p%20==0 or not isinstance(res,int): print(p,res,flush=True)
print('done')
