#!/usr/bin/env python3
"""Render the proposed entity graph as dependency-free SVG, HTML and Markdown."""
import html
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
R = 62

def esc(value):
    return html.escape(str(value), quote=True)


def route(start, end, via):
    points = [start, *via, end]
    def trim(center, toward):
        dx, dy = toward[0]-center[0], toward[1]-center[1]
        size = math.hypot(dx, dy)
        assert size > R, 'Route segment must clear its endpoint circle'
        return [center[0]+dx*R/size, center[1]+dy*R/size]
    points[0] = trim(start, points[1])
    points[-1] = trim(end, points[-2])
    # Corners are slightly rounded to match the reference's relation lines.
    parts = [f'M {points[0][0]:.2f} {points[0][1]:.2f}']
    for i in range(1, len(points)-1):
        a, b, c = points[i-1:i+2]
        before, after = math.dist(a, b), math.dist(b, c)
        radius = min(9, before/3, after/3)
        left = [b[k]+(a[k]-b[k])*radius/before for k in (0, 1)]
        right = [b[k]+(c[k]-b[k])*radius/after for k in (0, 1)]
        parts.append(f'L {left[0]:.2f} {left[1]:.2f} Q {b[0]} {b[1]} {right[0]:.2f} {right[1]:.2f}')
    parts.append(f'L {points[-1][0]:.2f} {points[-1][1]:.2f}')
    return ' '.join(parts)


def text_lines(lines, x, y, css):
    top = y - (len(lines)-1)*8
    spans = ''.join(f'<tspan x="{x}" y="{top+i*16}">{esc(line)}</tspan>' for i, line in enumerate(lines))
    return f'<text class="{css}" text-anchor="middle" dominant-baseline="middle">{spans}</text>'


def svg(view, nodes):
    pieces = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {view["width"]} {view["height"]}" role="group" aria-label="{esc(view["title"])}">',
      '<style>svg{background:white;color:#111;font-family:Arial,\"Apple SD Gothic Neo\",sans-serif}.edge-line{fill:none;stroke:#222;stroke-width:1.2}.derived{stroke-dasharray:6 4}.edge-label{font-size:11px;fill:#111;stroke:white;stroke-width:5;paint-order:stroke;stroke-linejoin:round}.node-circle{fill:white;stroke:#111;stroke-width:1.2}.node-label{font-size:14px;fill:#111}.node,.edge{cursor:pointer}.node:focus .node-circle,.node.selected .node-circle{stroke-width:3}.edge:focus .edge-line,.edge.selected .edge-line{stroke-width:2.8}.node:focus,.edge:focus{outline:none}.edge-hit{fill:none;stroke:transparent;stroke-width:14}</style>',
      '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 L 3 5 Z" fill="#222"/></marker></defs>']
    for e in view['edges']:
        a, b = view['positions'][e['from']], view['positions'][e['to']]
        d = route(a, b, e.get('via', []))
        mid = e.get('label_at', [(a[0]+b[0])/2, (a[1]+b[1])/2])
        pieces.append(f'<g class="edge" data-edge="{esc(e["id"])}" tabindex="0" role="button" aria-label="{esc(e["from"]+" → "+e["to"]+": "+", ".join(e["relations"]))}">')
        pieces.append(f'<title>{esc(e["condition"])}</title><path class="edge-hit" d="{d}"/><path class="edge-line {"derived" if e["derived"] else ""}" d="{d}" marker-end="url(#arrow)"/>')
        pieces.append(text_lines(e['relations'], *mid, 'edge-label')+'</g>')
    for name, (x, y) in view['positions'].items():
        pieces.append(f'<g class="node" data-node="{esc(name)}" tabindex="0" role="button" aria-label="{esc(name)} 필드와 식별 조건">')
        pieces.append(f'<title>{esc(nodes[name]["meaning"])}</title><circle class="node-circle" cx="{x}" cy="{y}" r="{R}"/>')
        pieces.append(text_lines(nodes[name]['label'], x, y, 'node-label')+'</g>')
    pieces.append('</svg>')
    return ''.join(pieces)


TEMPLATE = '''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>KubeScent · 노드와 관계</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#161616;background:#fff;font:14px/1.6 -apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo",sans-serif}header{padding:22px 28px 14px;border-bottom:1px solid #ddd}h1{font-size:23px;margin:0 0 5px}header p{margin:3px 0;color:#555}.status{font-size:12px}nav{display:flex;flex-wrap:wrap;gap:7px;margin:17px 0 0}button{font:inherit;border:1px solid #aaa;border-radius:6px;padding:7px 12px;background:#fff;cursor:pointer}button[aria-pressed=true]{background:#161616;color:#fff;border-color:#161616}button:focus-visible,a:focus-visible{outline:3px solid #3973d4;outline-offset:3px}main{display:grid;grid-template-columns:minmax(0,1fr) 350px;max-width:1600px;margin:auto;align-items:start}.diagram{min-width:0;padding:18px 24px}h2{font-size:17px;margin:0 0 6px}.diagram p{font-size:12px;color:#555;margin:0 0 12px}.graph{border:1px solid #bbb;border-radius:10px;overflow:auto}.graph svg{display:block;width:100%;min-width:690px;height:auto}.legend{display:flex;flex-wrap:wrap;gap:15px;margin-top:12px;font-size:12px;color:#555}.line{display:inline-block;width:24px;border-top:1px solid;vertical-align:middle;margin-right:5px}.line.dash{border-top-style:dashed}aside{border-left:1px solid #ddd;padding:22px 22px 30px;min-height:650px}aside h2{font-size:22px}aside h3{font-size:13px;margin:18px 0 5px}.badge{font-size:11px;letter-spacing:.05em;color:#666}aside p{margin:7px 0;font-size:13px}table{border-collapse:collapse;width:100%;font-size:12px;table-layout:fixed}th,td{border-bottom:1px solid #e5e5e5;padding:8px 4px;text-align:left;vertical-align:top;overflow-wrap:anywhere}th{width:43%;font-family:ui-monospace,monospace;font-weight:500}#identity{padding:9px;background:#f5f5f5;border-radius:5px;overflow-wrap:anywhere}#note{padding-left:10px;border-left:2px solid #555}a{color:#242424;text-underline-offset:3px}.links{margin-top:18px;font-size:12px}.links a{margin-right:12px}footer{padding:20px 28px;border-top:1px solid #ddd;font-size:12px;color:#666}@media(max-width:1000px){main{grid-template-columns:1fr}aside{border-left:0;border-top:1px solid #ddd;min-height:0}.diagram{padding:16px}}@media print{nav,footer,.links{display:none}main{display:block}.graph svg{min-width:0}aside{break-before:page}.diagram{padding:0}.graph{border:0}}
</style></head><body>
<header><h1>KubeScent · 노드와 관계</h1><p>Process · File · Network를 중심으로, 어떤 값을 저장하고 어떤 조건으로 연결하는지 봅니다.</p><p class="status">설계 2.1 · 현재 Go 구현과 구분합니다. 원은 노드 종류이며, 같은 종류의 실제 노드는 여러 개 생깁니다.</p><nav aria-label="그래프 범위">NAV</nav></header>
<main><section class="diagram"><h2 id="view-title"></h2><p id="view-note"></p><div class="graph" id="graph"></div><div class="legend"><span><i class="line"></i>원본에서 만든 관계 · 또는 구성 후보</span><span><i class="line dash"></i>식별·시간 검증 후 만든 관계</span><span>원과 화살표를 클릭하면 상세 설명을 볼 수 있습니다.</span></div><div class="links"><a id="svg-link" download>현재 그림 SVG</a><a href="nodes-and-edges.md">전체 노드·관계 설명</a><a href="../graph-model.md">모델 정리·구현 범위</a></div></section>
<aside aria-label="선택한 노드 또는 관계의 설명" aria-live="polite"><div class="badge" id="kind">NODE</div><h2 id="selection"></h2><p id="meaning"></p><h3 id="identity-title">식별 키</h3><p id="identity"></p><table id="fields" aria-label="저장하는 필드"><tbody></tbody></table><p id="note"></p><h3>현재 그림의 연결</h3><div id="connections"></div></aside></main>
<footer>노드 종류와 연결 조건을 표현하는 설계 SVG입니다. 별도 라이브러리나 네트워크 요청 없이 열립니다. 점선 관계에도 원본 Evidence·Projection·연결 방법을 남깁니다.</footer>
<script id="model-data" type="application/json">DATA</script>
<script>
const model = JSON.parse(document.getElementById('model-data').textContent);
const svgs = SVGS;
let current;
const byId = id => document.getElementById(id);
const set = (id, text) => { byId(id).textContent = text; };
function mark(selector) { document.querySelectorAll('#graph .selected').forEach(e => e.classList.remove('selected')); document.querySelector(selector)?.classList.add('selected'); }
function connections(edges) {
  const box = byId('connections'); box.replaceChildren();
  for (const edge of edges) { const p = document.createElement('p'); p.textContent = `${edge.from} → ${edge.to}: ${edge.relations.join(' / ')}`; box.append(p); }
}
function node(name) {
  const item = model.nodes[name]; set('kind','NODE'); set('selection',name);set('meaning',item.meaning);set('identity-title','식별 키');set('identity',item.key);set('note',item.note || '모든 추가 필드는 해당 Projection의 FieldValue로 보존합니다.');
  const body = byId('fields').querySelector('tbody'); body.replaceChildren();
  for (const f of item.fields) { const row=document.createElement('tr'); const key=document.createElement('th');key.scope='row';key.textContent=f.name;const val=document.createElement('td');val.textContent=f.meaning;row.append(key,val);body.append(row); }
  connections(current.edges.filter(e => e.from === name || e.to === name)); mark(`[data-node="${name}"]`);
}
function edge(id) {
  const item=current.edges.find(e=>e.id===id);set('kind','RELATIONSHIP');set('selection',item.relations.join(' / '));set('meaning',`${item.from} → ${item.to}`);set('identity-title','생성 조건');set('identity',item.condition);set('note',item.derived?'식별·시각·source 범위가 확인된 경우에만 만듭니다. 확인할 수 없으면 원본과 문맥을 남기고 관계를 생략합니다.':'관계의 source_paths와 projection_id를 남깁니다. 관계의 존재가 공격 성공을 뜻하지는 않습니다.');byId('fields').querySelector('tbody').replaceChildren();connections([item]);mark(`[data-edge="${id}"]`);
}
function view(id) {
  current=model.views.find(v=>v.id===id) || model.views[0];byId('graph').innerHTML=svgs[current.id];set('view-title',current.title);set('view-note',current.subtitle);byId('svg-link').href=`graph-model-${current.id}.svg`;
  document.querySelectorAll('nav button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.view===current.id)));
  node(current.positions.Process ? 'Process' : Object.keys(current.positions)[0]);
}
document.querySelector('nav').addEventListener('click',e=>{const b=e.target.closest('button');if(b){location.hash=b.dataset.view;view(b.dataset.view);}});
byId('graph').addEventListener('click',e=>{const target=e.target.closest('[data-node],[data-edge]');if(target){target.dataset.node?node(target.dataset.node):edge(target.dataset.edge);}});
byId('graph').addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){const t=e.target.closest('[data-node],[data-edge]');if(t){e.preventDefault();t.dataset.node?node(t.dataset.node):edge(t.dataset.edge);}}});
window.addEventListener('hashchange',()=>view(location.hash.slice(1)));
view(location.hash.slice(1));
</script></body></html>
'''


def main():
    model = json.loads((ROOT/'graph-model.json').read_text())
    assert model['format'] == 'kubescent-entity-graph'
    assert {'Process','File','Network'} <= model['views'][0]['positions'].keys()
    seen = set()
    images = {}
    for view in model['views']:
        assert set(view['positions']) <= model['nodes'].keys()
        for name, point in view['positions'].items():
            assert R <= point[0] <= view['width']-R and R <= point[1] <= view['height']-R, name
        for e in view['edges']:
            assert e['id'] not in seen and e['condition'] and e['relations']
            seen.add(e['id'])
            assert e['from'] in view['positions'] and e['to'] in view['positions']
        images[view['id']] = svg(view, model['nodes'])
        (ROOT/f'graph-model-{view["id"]}.svg').write_text(images[view['id']])
    data = json.dumps(model, ensure_ascii=False).replace('<', '\\u003c')
    image_data = json.dumps(images, ensure_ascii=False).replace('<', '\\u003c')
    nav = ''.join(f'<button type="button" data-view="{esc(v["id"])}" aria-pressed="false">{esc(v["tab_label"])}</button>' for v in model['views'])
    page = TEMPLATE.replace('NAV', nav).replace('DATA', data).replace('SVGS', image_data)
    (ROOT/'graph-model.html').write_text(page)
    # A static image and Markdown keep the model useful without JavaScript.
    (ROOT/'graph-model.svg').write_text(images[model['views'][0]['id']])
    md = ['# KubeScent 노드와 연결 설명', '', 'Process·File·Network를 실제 정점으로 표시한 설계 2.1입니다. 현재 Go 구현에 이 구조가 적재됐다는 뜻은 아닙니다.', '', '[인터랙티브 그림](https://raw.githubusercontent.com/wiki/gs-kikim/kubesent/model/graph-model.html)에서 원과 화살표를 클릭하면 같은 설명을 볼 수 있습니다.', '', '## 컨텍스트 (Background)', '', '원 하나는 노드 종류를 나타냅니다. 하나의 Process가 여러 사건에서 공유될 수 있고, 각 사건 당시의 값은 ProcessContext에 남습니다. 그림의 자기 관계도 같은 종류의 다른 인스턴스를 연결할 수 있다는 뜻입니다.', '', '## 직관 (Intuition Before Details)', '', '행동의 주체는 Process, 대상 파일은 File, 통신 관측은 Network에 둡니다. 신원을 확인하지 못해도 ProcessContext와 FileContext를 보존합니다.', '', '그림은 노드 종류와 설계상의 연결 조건을 설명합니다. 전체 구현 상태와 실측 범위는 [모델 정리](https://github.com/gs-kikim/kubesent/wiki/graph-model)와 [실측 검증](https://github.com/gs-kikim/kubesent/wiki/runtime-permissions)을 참고합니다.', '']
    for v in model['views']:
        md += ['## '+v['title'], '', v['subtitle'], '', f'![{v["title"]}](https://raw.githubusercontent.com/wiki/gs-kikim/kubesent/model/graph-model-{v["id"]}.svg)', '', '| 출발 | 관계 | 도착 | 생성 조건 |', '|---|---|---|---|']
        for e in v['edges']:
            md.append(f'| {e["from"]} | {" / ".join(e["relations"])} | {e["to"]} | {e["condition"]}'+(' 식별 후 파생 관계입니다.' if e['derived'] else '')+' |')
        md.append('')
    md += ['## 각 노드가 저장하는 값', '', '키는 설계상의 식별 계약입니다. source에서 없는 값을 만들어 채우지 않으며, 표에 없는 추가 필드는 FieldValue로 보존합니다.', '']
    for name, n in model['nodes'].items():
        md += ['### '+name, '', n['meaning'], '', '**식별 키:** '+n['key'], '', '| 값 | 의미 |', '|---|---|']
        md += [f'| `{f["name"]}` | {f["meaning"]} |' for f in n['fields']]
        md += ['', n['note'] or '추가 원본 필드는 FieldValue로 보존합니다.', '']
    (ROOT/'nodes-and-edges.md').write_text('\n'.join(md))
    print(f'Rendered {len(model["views"])} views, {len(model["nodes"])} node definitions, {len(seen)} drawn edges')


if __name__ == '__main__':
    main()
