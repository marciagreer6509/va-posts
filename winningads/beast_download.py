# WinningAds -> Beast downloader (study copy). Run on the Beast:  python beast_download.py D:\research\winningads [--videos-only] [--category 8] [--limit 500]
# Pulls the site's public ad list (same API the site uses), then downloads each ad's media with resume + 4 workers.
# Full set ~45.5k ads ~ 390 GB (videos ~360 GB, mean 12 MB). Safe to stop and re-run: finished files are skipped.
import sys, os, json, time, argparse, urllib.request, concurrent.futures as F
K='sb_publishable_Ii2hQ-b3zGVJh21Bz8-zQw_blMH2YHf'; U='https://huqufqvgioiblzrwlops.supabase.co/rest/v1/ads'
p=argparse.ArgumentParser(); p.add_argument('out'); p.add_argument('--videos-only',action='store_true')
p.add_argument('--category',type=int); p.add_argument('--limit',type=int); p.add_argument('--workers',type=int,default=4)
A=p.parse_args(); os.makedirs(A.out,exist_ok=True); H={'apikey':K,'User-Agent':'Mozilla/5.0'}
cols='id,source_ad_id,brand_name,page_id,category_id,headline,primary_text,cta_text,landing_url,video_url,poster_url,started_running_on,created_at,media_type,tags,collation_count,publisher_platforms'
rows=[];off=0
while True:
    q=f'{U}?select={cols}&order=created_at.desc&offset={off}&limit=1000'
    if A.category: q+=f'&category_id=eq.{A.category}'
    if A.videos_only: q+='&media_type=eq.video'
    d=json.load(urllib.request.urlopen(urllib.request.Request(q,headers=H),timeout=60)); rows+=d; off+=len(d)
    if len(d)<1000 or (A.limit and len(rows)>=A.limit): break
    time.sleep(0.5)
if A.limit: rows=rows[:A.limit]
json.dump(rows,open(os.path.join(A.out,'ads.json'),'w',encoding='utf-8'),ensure_ascii=False)
print(len(rows),'ads listed')
def get(x):
    u=x['video_url'] if x['media_type']=='video' else x['poster_url']
    f=os.path.join(A.out,'media',x['source_ad_id']+os.path.splitext(u)[1]); os.makedirs(os.path.dirname(f),exist_ok=True)
    if os.path.exists(f) and os.path.getsize(f)>0: return 'skip'
    for t in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=120) as r, open(f+'.part','wb') as o:
                while True:
                    b=r.read(1<<20)
                    if not b: break
                    o.write(b)
            os.replace(f+'.part',f); return 'ok'
        except Exception as e: time.sleep(5*(t+1)); err=str(e)
    return 'fail '+err

with F.ThreadPoolExecutor(A.workers) as ex:
    for i,r in enumerate(ex.map(get,rows)):
        if r.startswith('fail'): print(rows[i]['source_ad_id'],r)
        if i%200==0: print(i,'/',len(rows),flush=True)
print('done')
