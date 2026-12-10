"""Create a self-contained, coordinate-free HTML summary from aggregate results."""
import argparse
import html
import json
from pathlib import Path


def val(x):return '—' if x is None else f'{x:.3f}'


def render(regional,temporal,out):
    a=json.loads(Path(regional).read_text(encoding='utf-8'));t=json.loads(Path(temporal).read_text(encoding='utf-8'))
    if a['selected'] != t['species']:
        raise ValueError('Regional and temporal results refer to different species')
    rows=[]
    for x in a['candidates']:
        if x.get('error'):
            rows.append(f'<tr><td><i>{html.escape(x["species"])}</i></td><td colspan="4">无法计算</td></tr>');continue
        c=x['comparison'];rows.append(f'<tr><td><i>{html.escape(x["species"])}</i></td><td>{x["presence_cells"]}</td><td>{val(c["random"]["mean_forest_auc"])}</td><td>{val(c["spatial"]["mean_forest_auc"])}</td><td>{val(c["spatial"]["mean_distance_null_auc"])}</td></tr>')
    selected=next(x for x in a['candidates'] if x['species']==a['selected'])
    folds=' / '.join(val(x['models']['forest']['auc']) for x in selected['cv_folds'] if x['status']=='ok')
    h=a['holdout']
    doc=f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>华南鸟类分布模型空间可靠性</title><style>
    :root{{--ink:#172f32;--muted:#546c6b;--green:#226f63;--line:#dce9e5;--paper:#f3f7f5}}*{{box-sizing:border-box}}body{{font:16px/1.7 system-ui,"Noto Sans CJK SC",sans-serif;color:var(--ink);background:var(--paper);margin:0}}main{{max-width:1080px;margin:auto;padding:48px 28px 80px}}.tag{{font-size:12px;letter-spacing:.15em;font-weight:700;color:var(--green)}}h1{{font-size:clamp(30px,4vw,48px);line-height:1.2;margin:12px 0 18px}}.lead{{max-width:850px;color:var(--muted);font-size:17px}}section{{background:white;border:1px solid var(--line);border-radius:14px;padding:24px 28px;margin-top:18px}}h2{{font-size:21px;margin:0 0 14px}}.grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}}.metric{{padding:18px;background:#f3f8f5;border-radius:10px}}.label{{font-size:13px;color:var(--muted)}}.num{{font-size:31px;font-weight:700;color:var(--green);line-height:1.2;margin:7px 0}}.note{{color:var(--muted);font-size:14px}}.warning{{border-left:4px solid #b68935;background:#fff9ec;padding:12px 16px;margin:20px 0 0}}table{{border-collapse:collapse;width:100%;min-width:670px}}th,td{{text-align:left;padding:10px;border-bottom:1px solid var(--line);font-size:14px}}th{{color:var(--muted)}}.scroll{{overflow-x:auto}}@media(max-width:700px){{main{{padding:28px 16px}}.grid{{grid-template-columns:1fr}}section{{padding:20px}}}}
    </style></head><body><main><div class="tag">SOUTH CHINA · MODEL VALIDATION</div><h1>华南鸟类分布模型<br>空间可靠性评估</h1><p class="lead">以十种区域鸟类的出现记录为样本，对比随机交叉验证、空间分块及地理距离零模型。本轮按空间交叉验证规则选择的物种为 <i>{html.escape(a["selected"])}</i>。</p>
    <section><h2>入选物种：空间与时间评价</h2><div class="grid"><div class="metric"><div class="label">空间五折 · 森林 AUC 均值</div><div class="num">{val(selected['cv_mean_auc'])}</div><div class="note">五折 {folds}</div></div><div class="metric"><div class="label">空间保留集 · 森林 AUC</div><div class="num">{val(h['forest_auc'])}</div><div class="note">出现 {h['presence']} 网格，背景 {h['background']} 网格</div></div><div class="metric"><div class="label">2025 年新网格 · 森林 AUC</div><div class="num">{val(t['forest_auc'])}</div><div class="note">出现 {t['test_presence']} 网格，背景 {t['test_background']} 网格</div></div></div><div class="warning">2025 年地理距离零模型 AUC 为 <b>{val(t['distance_null_auc'])}</b>。两种方法的结果均来自同源机会性记录与随机背景，不能视为独立野外验证。</div></section>
    <section><h2>十种鸟类：训练区比较</h2><div class="scroll"><table><thead><tr><th>物种</th><th>出现网格</th><th>随机五折森林</th><th>空间五折森林</th><th>空间五折距离零模型</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div><p class="note">各列为出现相对于背景的 AUC；折均值未作为独立重复试验，随机与空间划分反映不同预测任务。出现网格不足或单一类别的折不计算 AUC。</p></section>
    <section><h2>数据与解释范围</h2><p>GBIF 搜索 API 的记录按服务器顺序截断；本研究的空间矩形不是行政边界或物种可达区。空间块无缓冲，2025 年记录与历史数据可能来自相同发布源，背景点不代表确认缺失。研究不能据此推断物种真实出现概率或未来迁移。</p></section></main></body></html>'''
    Path(out).parent.mkdir(parents=True,exist_ok=True);Path(out).write_text(doc,encoding='utf-8')


def main():
    p=argparse.ArgumentParser();p.add_argument('--regional',default='assets/十物种空间评估.json');p.add_argument('--temporal',default='assets/后续年份评估.json');p.add_argument('--output',default='outputs/regional/report.html');a=p.parse_args();render(a.regional,a.temporal,a.output)

if __name__=='__main__':main()
