import base64
import html
import json
from pathlib import Path
import numpy as np
import rasterio
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .core import BOUNDS, SEED, sha256, read_climate, clean_occurrences, build_samples, evaluate, model, novelty_mask, predict_grid, gate
from . import __version__


def raster_write(path, array, transform, crs):
    arr=np.asarray(array,dtype='float32');arr=np.where(np.isfinite(arr),arr,-9999)
    with rasterio.open(path,'w',driver='GTiff',height=arr.shape[0],width=arr.shape[1],count=1,dtype='float32',crs=crs,transform=transform,nodata=-9999,compress='deflate') as dst: dst.write(arr,1)


def render_maps(cur_score, future_score, novel, out):
    fig,axes=plt.subplots(1,3,figsize=(13,4.1),constrained_layout=True)
    layers=[cur_score,future_score,novel.astype(float)]; titles=['Current score (1970–2000)','Future score (BCC SSP245, 2041–2060)','Outside training range (not MESS)']
    for ax,layer,title in zip(axes,layers,titles):
        im=ax.imshow(layer,origin='upper',extent=(BOUNDS[0],BOUNDS[2],BOUNDS[1],BOUNDS[3]),vmin=0,vmax=1,cmap='viridis' if 'range' not in title else 'Reds')
        ax.set_title(title,fontsize=9);ax.set_xlabel('Longitude');ax.set_ylabel('Latitude');fig.colorbar(im,ax=ax,shrink=.70)
    fig.suptitle('Exploratory only — relative scores, NOT probability or observed migration',fontsize=10)
    fig.savefig(out,dpi=150);plt.close(fig)


def make_report(results, image_path, out):
    safe=lambda x:html.escape(str(x))
    passed=results['exploratory_gate']['passed']
    title='试点验证通过管理阈值（仍需独立验证）' if passed else '空间验证未通过：只可展示流程，不能作为预测结论'
    tables=''.join(f"<tr><td>{x['fold']}</td><td>{x['test_presence']}</td><td>{x['test_background']}</td><td>{safe(x['status'])}</td><td>{x['models'].get('logistic',{}).get('auc',float('nan')):.3f}</td><td>{x['models'].get('forest',{}).get('auc',float('nan')):.3f}</td></tr>" for x in results['spatial_cv'])
    png=base64.b64encode(Path(image_path).read_bytes()).decode()
    doc=f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>华南物种气候适宜性试点</title><style>body{{font:16px/1.7 system-ui,sans-serif;margin:0;background:#f4f7f3;color:#20322b}}main{{max-width:1050px;margin:auto;padding:36px 24px}}h1{{font-size:clamp(28px,4vw,40px);line-height:1.2}}.tag{{color:#246454;font-weight:bold;letter-spacing:.1em}}.card{{background:white;padding:24px;margin:20px 0;border-radius:14px;box-shadow:0 5px 22px #142c1b10}}.warn{{background:#fff3d8;border-left:5px solid #c98718}}table{{width:100%;border-collapse:collapse}}td,th{{padding:8px;text-align:left;border-bottom:1px solid #ddd}}img{{width:100%;height:auto}}.muted{{color:#4f6257;font-size:14px}}@media(max-width:600px){{.scroll{{overflow:auto}}}}</style></head><body><main><div class="tag">AI FOR SCIENCE · RESEARCH PROTOTYPE</div><h1>华南物种气候适宜性<br>与外推风险试点</h1><p>{safe(results["species"])} · 双气候变量 · 空间分块验证</p><section class="card warn"><b>{safe(title)}</b><p>{safe(results['exploratory_gate']['reason'])}</p><p>气候适宜性分数不是出现概率，也不是适应能力或实际迁移轨迹。此页仅研究原型，不能作为保护管理依据。</p></section><section class="card"><h2>当前结果</h2><p>保留出现网格 {results['sample_counts']['presence_cells']}；背景网格 {results['sample_counts']['background_cells']}；使用 2° 方格、5 折空间验证。背景点并非确认缺失。矩形范围不等同于华南行政区或物种可达区。</p><div class="scroll"><table><thead><tr><th>折</th><th>出现网格</th><th>背景网格</th><th>状态</th><th>逻辑回归 AUC</th><th>随机森林 AUC</th></tr></thead><tbody>{tables}</tbody></table></div><p class="muted">AUC 是对本次抽样背景的排序表现；折间不独立，不能视为5个独立实验。门槛是项目管理约定，非生态学定律。</p></section><section class="card"><h2>情景演示与外推</h2><img src="data:image/png;base64,{png}" alt="当前、未来气候分数及变量范围外区域"><p>未来情景仅 BCC-CSM2-MR、SSP2-4.5、2041–2060；右图标记至少一个变量超出当前训练样本范围，不是 MESS，也不能识别变量组合新颖性。模型性能不达标时，未来图只能用于测试代码。</p></section><section class="card"><h2>数据与限制</h2><p>GBIF 搜索 API 按返回顺序截取，不是正式 DOI 下载；保留不明野生状态或坐标精度的记录，存在采样与栽培混杂。WorldClim 2.1 1970–2000 与记录年份不完全对应。未使用地面独立样地、土壤、土地利用、传播和种群数据。</p><p>完整数据与方法、清洗规则、许可和复现命令见仓库 README 和 docs。若要正式研究，需独立核对分类、野生状态、研究区域、数据集许可和外部验证。</p></section></main></body></html>'''
    Path(out).write_text(doc,encoding='utf-8')


def run(occ,current1,current12,future,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    cur,fut,transform,crs=read_climate(current1,current12,future)
    cells,clean=clean_occurrences(occ,transform,cur.shape[:2]);X,y,groups,pc,bg=build_samples(cur,transform,cells)
    folds=evaluate(X,y,groups);passed,why=gate(folds)
    m=model('forest');m.fit(X,y)
    current=predict_grid(m,cur);future_score=predict_grid(m,fut)
    valid=np.isfinite(fut).all(axis=2);novel=np.full(valid.shape,np.nan);novel[valid]=novelty_mask(X,fut[valid]).astype(float)
    raster_write(out/'current_score.tif',current,transform,crs);raster_write(out/'future_score_diagnostic.tif',future_score,transform,crs);raster_write(out/'outside_univariate_range.tif',novel,transform,crs)
    render_maps(current,future_score,novel,out/'diagnostic_maps.png')
    hashes={k:sha256(p) for k,p in [('gbif_snapshot',occ),('current_bio1',current1),('current_bio12',current12),('future_stack',future)]}
    meta_path=Path(occ).with_suffix('.meta.json')
    species='Unknown: verify occurrence taxonomy'
    if meta_path.exists():
        meta=json.loads(meta_path.read_text(encoding='utf-8'))
        species=meta.get('match',{}).get('canonicalName',species)
    results={'version':__version__,'species':species,'bbox_wgs84':BOUNDS,'occurrence_years':[1980,2024],'climate_baseline':'1970–2000','future':'BCC-CSM2-MR SSP245 2041–2060','features':['BIO1','BIO12'],'seed':SEED,'background_sampling':'uniform valid raster cells in rectangle, excluding occupied cells; not absences','spatial_block_degrees':2,'sample_counts':{'presence_cells':len(pc),'background_cells':len(bg),'blocks':len(set(groups))},'cleaning_counts':clean,'spatial_cv':folds,'exploratory_gate':{'passed':passed,'reason':why},'future_outside_univariate_range_fraction':float(np.nanmean(novel)),'input_sha256':hashes,'caveats':['search API convenience sample, not download DOI','climate baseline differs from many record years','unknown cultivation and uncertainty retained','rectangle is not accessible area','scores are not occurrence probabilities','single scenario; no independent ground truth','novelty is univariate range only, not MESS']}
    (out/'results.json').write_text(json.dumps(results,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
    make_report(results,out/'diagnostic_maps.png',out/'index.html')
    print(json.dumps({'samples':results['sample_counts'],'gate':results['exploratory_gate'],'fold_auc':[x['models'].get('forest',{}).get('auc') for x in folds],'outputs':str(out)},ensure_ascii=False,indent=2))
