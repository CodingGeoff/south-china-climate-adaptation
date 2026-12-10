"""Fixed candidate screening with a reserved block-level holdout.

Exploratory design only. Search data and non-commercial climate data remain local.
See the methods and results in README.md.
"""
import argparse
import base64
import hashlib
import html
import json
from pathlib import Path
from contextlib import ExitStack
import numpy as np
import rasterio
from rasterio.windows import from_bounds, transform as window_transform
from sklearn.metrics import roc_auc_score, average_precision_score
from .core import BOUNDS,SEED,same_grid,sha256,clean_occurrences,build_samples,evaluate,gate,model,novelty_mask,predict_grid
from .gbif import fetch
from .run import raster_write,render_maps

SPECIES=('Schima superba','Lithocarpus glaber','Castanopsis eyrei','Quercus glauca')
BANDS=(1,6,12,14)


def input_name(species):return species.replace(' ','_')


def fetch_all(folder):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    for sp in SPECIES:
        target=folder/(input_name(sp)+'.csv')
        meta=fetch(sp,target,limit=5000)
        print(sp,'downloaded',meta['downloaded'],'of',meta['total_api_at_query'],flush=True)


def read_four(current_dir,future):
    with ExitStack() as stack:
        now=[stack.enter_context(rasterio.open(Path(current_dir)/f'wc2.1_10m_bio_{b}.tif')) for b in BANDS]
        f=stack.enter_context(rasterio.open(future));ref=now[0]
        if ref.crs is None or ref.crs.to_epsg()!=4326:raise ValueError('Requires EPSG:4326')
        if any(not same_grid(ref,x) for x in [*now[1:],f]):raise ValueError('Grid mismatch; no implicit resampling')
        if f.count<max(BANDS):raise ValueError('Future stack lacks required bands')
        if any(v!=1 for d in [*now,f] for v in d.scales) or any(v!=0 for d in [*now,f] for v in d.offsets):raise ValueError('Inspect raster scales before proceeding')
        w=from_bounds(*BOUNDS,transform=ref.transform).round_offsets().round_lengths()
        if w.col_off<0 or w.row_off<0 or w.col_off+w.width>ref.width or w.row_off+w.height>ref.height:raise ValueError('Bounds outside grid')
        def band(d,i):return d.read(i,window=w,masked=True).astype('float64').filled(np.nan)
        cur=np.stack([band(x,1) for x in now],axis=-1);future_arr=np.stack([band(f,i) for i in BANDS],axis=-1)
        return cur,future_arr,window_transform(w,ref.transform),ref.crs


def is_holdout(group):
    digest=hashlib.sha256(('holdout-v1:'+str(group)).encode()).digest()
    return int.from_bytes(digest[:8],'big')%5==0


def candidate(current,transform,csvpath,sp):
    cells,clean=clean_occurrences(csvpath,transform,current.shape[:2]);X,y,groups,pc,bg=build_samples(current,transform,cells)
    hold=np.array([is_holdout(g) for g in groups],dtype=bool)
    if len(set(y[~hold]))!=2 or len(set(groups[~hold]))<5:raise ValueError('Training groups/classes insufficient')
    folds=evaluate(X[~hold],y[~hold],groups[~hold]);passed,reason=gate(folds)
    vals=[x['models'].get('forest',{}).get('auc') for x in folds]
    mean=float(np.mean(vals)) if all(x is not None for x in vals) else None
    summary={'species':sp,'input_sha256':sha256(csvpath),'cleaning_counts':clean,'presence_cells':len(pc),'background_cells':len(bg),'training_presence':int(np.sum(y[~hold]==1)),'holdout_presence':int(np.sum(y[hold]==1)),'training_blocks':len(set(groups[~hold])),'holdout_blocks':len(set(groups[hold])),'cv_folds':folds,'cv_mean_auc':mean,'cv_gate_passed':passed,'cv_gate_reason':reason}
    return summary,(X,y,groups,hold)


def pick(summaries):
    viable=[x for x in summaries if x.get('cv_mean_auc') is not None]
    if not viable:raise ValueError('All candidates lack evaluable CV results')
    passing=[x for x in viable if x['cv_gate_passed']]
    pool=passing or viable
    return sorted(pool,key=lambda x:(-x['cv_mean_auc'],-x['training_presence'],x['species']))[0]


def report_html(results,mapfile,outfile):
    esc=html.escape
    rows=[]
    for x in results['candidates']:
        if x.get('error'):rows.append(f"<tr><td>{esc(x['species'])}</td><td>—</td><td>—</td><td>—</td><td>失败：{esc(x['error'])}</td></tr>");continue
        vals=' / '.join(f"{f['models']['forest']['auc']:.3f}" if f['status']=='ok' else '—' for f in x['cv_folds'])
        avg=f"{x['cv_mean_auc']:.3f}" if x['cv_mean_auc'] is not None else '无法计算'
        rows.append(f"<tr><td>{esc(x['species'])}</td><td>{x['presence_cells']}</td><td>{vals}</td><td>{avg}</td><td>{'通过' if x['cv_gate_passed'] else '未通过'}</td></tr>")
    chosen=results['selected'];h=results['holdout'];pass_both=results['both_gates_passed']
    badge='内部探索门通过，仍须独立样地验证' if pass_both else '探索与保留块综合门未通过：未来图仅为管线演示'
    hauc=f"{h['auc']:.3f}" if h.get('auc') is not None else '无法计算'
    pic=base64.b64encode(Path(mapfile).read_bytes()).decode()
    text=f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>华南物种筛选与空间验证</title><style>body{{font:16px/1.65 system-ui,sans-serif;color:#20332c;background:#f3f7f4;margin:0}}main{{max-width:1100px;margin:auto;padding:36px 24px}}h1{{line-height:1.2;font-size:clamp(28px,4vw,42px)}}.eyebrow{{color:#237161;font-weight:700;letter-spacing:.1em}}section{{background:#fff;padding:24px;margin:20px 0;border-radius:15px;box-shadow:0 5px 30px #142c1b0c}}.warn{{background:#fff3d8;border-left:5px solid #c98718}}.ok{{background:#e6f5ec;border-left:5px solid #27976e}}table{{border-collapse:collapse;width:100%}}th,td{{text-align:left;border-bottom:1px solid #dde8e0;padding:9px}}.scroll{{overflow-x:auto}}img{{width:100%}}small{{color:#536a5d}}</style><main><div class="eyebrow">AI FOR SCIENCE · OPEN RESEARCH</div><h1>华南物种气候适宜性<br>与空间外推风险</h1><p>{len(results["candidates"])}种候选、固定规则筛选、保留空间块验证。只评估出现记录相对背景的排序。</p><section class="{'ok' if pass_both else 'warn'}"><b>{badge}</b><p>筛选物种：<i>{esc(chosen)}</i>；保留块 AUC：{hauc}；保留块出现网格 {h['presence']}，背景网格 {h['background']}。</p><p>两个门槛均为项目管理指标，不代表野外分布、适应能力或未来迁移已经证明。</p></section><section><h2>全部候选：训练区五折结果</h2><div class="scroll"><table><thead><tr><th>物种</th><th>出现网格</th><th>森林逐折 AUC</th><th>平均</th><th>探索门</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div><p><small>选择和特征参考了已有论文及先前木荷失败结果，多物种比较存在选择效应；空间块无缓冲，相邻块可能跨组，不能声称独立现场验证。背景不是缺失。</small></p></section><section><h2>未来情景与变量范围</h2><img src="data:image/png;base64,{pic}" alt="当前和未来相对分数及单变量范围外标记"><p>BCC-CSM2-MR、SSP2-4.5、2041–2060，只是一个情景。图不是迁移轨迹；右图不是 MESS、不代表完整多变量支持或统计置信度。</p></section><section><h2>数据和限制</h2><p>GBIF 搜索 API 动态快照，无正式下载 DOI；矩形不是华南行政区或物种可达区。未知野生状态被保留，观测与栽培偏差、记录时间与气候基准不匹配、多模式和独立样地均未解决。</p><p>代码、完整选择规则、逐折结果与引用见仓库。正式保护决策不可直接使用。</p></section></main></html>'''
    Path(outfile).write_text(text,encoding='utf-8')


def run_screening(folder,current_dir,future,out,species=SPECIES,protocol='README.md#方法'):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);cur,fut,tf,crs=read_four(current_dir,future)
    summaries=[];samples={}
    for sp in species:
        path=Path(folder)/(input_name(sp)+'.csv')
        try:
            summary,sample=candidate(cur,tf,path,sp);summaries.append(summary);samples[sp]=sample
            print(sp,'CV mean:',summary['cv_mean_auc'],'gate:',summary['cv_gate_passed'],flush=True)
        except (ValueError,OSError) as e:
            summaries.append({'species':sp,'error':str(e)});print(sp,'FAILED:',e,flush=True)
    sel=pick(summaries);X,y,groups,hold=samples[sel['species']]
    nh=int(np.sum(y[hold]==1));nb=int(np.sum(y[hold]==0))
    hold_result={'presence':nh,'background':nb,'blocks':len(set(groups[hold])),'auc':None,'average_precision':None,'passed':False,'note':'Reserved blocks, not independent site or temporal validation; no spatial buffer.'}
    if nh>0 and nb>0:
        m=model('forest');m.fit(X[~hold],y[~hold]);pred=m.predict_proba(X[hold])[:,1]
        hold_result['auc']=float(roc_auc_score(y[hold],pred));hold_result['average_precision']=float(average_precision_score(y[hold],pred));hold_result['passed']=nh>=5 and hold_result['auc']>=.70
    both=bool(sel['cv_gate_passed'] and hold_result['passed'])
    # Freeze all evaluations before refitting final exploratory surface on all available data.
    m=model('forest');m.fit(X,y);current_score=predict_grid(m,cur);future_score=predict_grid(m,fut)
    valid=np.isfinite(fut).all(axis=2)
    if not valid.any():raise ValueError('Future has no valid cells')
    novel=np.full(valid.shape,np.nan);novel[valid]=novelty_mask(X,fut[valid]).astype(float)
    raster_write(out/'current_score.tif',current_score,tf,crs);raster_write(out/'future_score_diagnostic.tif',future_score,tf,crs);raster_write(out/'outside_univariate_range.tif',novel,tf,crs)
    render_maps(current_score,future_score,novel,out/'diagnostic_maps.png')
    data={'protocol':protocol,'candidate_order':list(species),'features':['BIO1','BIO6','BIO12','BIO14'],'training_climate':'WorldClim 2.1 1970–2000','future':'BCC-CSM2-MR SSP245 2041–2060','seed':SEED,'sampling':'GBIF CN search API; 1980–2024 records; 2000 uniform backgrounds; 2-degree blocks','holdout_assignment':'sha256(holdout-v1:block_id) first 8 bytes big endian modulo 5 equals 0','candidates':summaries,'selected':sel['species'],'selection':'Best passing mean CV AUC; if none, best mean strictly for failure analysis','holdout':hold_result,'both_gates_passed':both,'final_model':'RF refit on all samples after all evaluation, only for exploratory maps','future_outside_range_fraction':float(np.nanmean(novel)),'climate_hashes':{**{f'BIO{b}':sha256(Path(current_dir)/f'wc2.1_10m_bio_{b}.tif') for b in BANDS},'future':sha256(future)},'limitations':['prior four-species CV and Lithocarpus holdout results unblinded for broader round' if tuple(species)!=SPECIES else 'prior Schima baseline unblinded','candidate selection based on API counts and literature','multiple species explored; selection bias','holdout spatial blocks unbuffered and same data source','unknown wild/cultivated status and sampling effort','GBIF search API has no bulk DOI','single climate scenario and no independent field verification','univariate range flag is not MESS']}
    (out/'screening_results.json').write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
    report_html(data,out/'diagnostic_maps.png',out/'index.html')
    print(json.dumps({'selected':sel['species'],'cv_gate_passed':sel['cv_gate_passed'],'holdout':hold_result,'both_gates_passed':both},indent=2,ensure_ascii=False))


def main():
    p=argparse.ArgumentParser(description='Fixed four-species exploratory screening')
    sub=p.add_subparsers(dest='cmd',required=True)
    f=sub.add_parser('fetch');f.add_argument('--folder',default='data/raw/candidates')
    r=sub.add_parser('run');r.add_argument('--folder',default='data/raw/candidates');r.add_argument('--current',default='data/climate/current');r.add_argument('--future',default='data/climate/future/bcc_ssp245_2041_2060.tif');r.add_argument('--output',default='outputs/screening')
    a=p.parse_args()
    if a.cmd=='fetch':fetch_all(a.folder)
    else:run_screening(a.folder,a.current,a.future,a.output)

if __name__=='__main__':main()
