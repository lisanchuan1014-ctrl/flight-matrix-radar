"""渲染极简现代风格的 90 天「多出发地 × 多目的地」与返程监控机票比价大盘 HTML。"""
import argparse
import html as html_mod
import json
import sys
import traceback
from pathlib import Path

GENERIC_AIRLINES = {"携程特惠", "含税低价", "低价", ""}

CSS = """
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
:root{
  --bg:#f8f9fb;
  --surface:#ffffff;
  --border:#eceef2;
  --border-subtle:#f1f5f9;
  --ink:#0f172a;
  --ink-2:#475569;
  --ink-3:#94a3b8;
  --win:#e11d48;
  --win-bg:#fff1f2;
  --win-bg-hover:#ffe4e6;
  --deal:#059669;
  --deal-bg:#ecfdf5;
  --deal-bg-hover:#d1fae5;
  --transit:#2563eb;
  --transit-bg:#eff6ff;
  --radius:14px;
  --shadow:0 1px 2px rgba(15,23,42,.04)
}
html{scroll-behavior:smooth;-webkit-font-smoothing:antialiased;-moz-osx-font-smoothing:grayscale}
body{
  font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text","PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;
  background:var(--bg);
  color:var(--ink);
  line-height:1.5;
  font-size:14px
}
.num{font-variant-numeric:tabular-nums}
.page{max-width:1160px;margin:0 auto;padding:32px 20px 64px}

/* 顶部极简页头 */
.header{
  display:flex;align-items:flex-end;justify-content:space-between;
  gap:16px;flex-wrap:wrap;
  padding-bottom:20px;margin-bottom:24px;
  border-bottom:1px solid var(--border)
}
.title-row{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.title-row h1{font-size:20px;font-weight:700;letter-spacing:-.02em;color:var(--ink)}
.live-pill{
  display:inline-flex;align-items:center;gap:6px;
  font-size:12px;color:var(--ink-2);
  background:var(--surface);border:1px solid var(--border);
  padding:2px 10px;border-radius:999px
}
.dot-live{width:6px;height:6px;border-radius:999px;background:#10b981;flex-shrink:0}
.header-sub{font-size:12.5px;color:var(--ink-3);margin-top:6px}
.header-right{display:flex;flex-direction:column;align-items:flex-end;gap:8px}
.nav{display:flex;align-items:center;gap:4px;background:#eef0f4;padding:3px;border-radius:10px}
.nav a{
  text-decoration:none;font-size:12.5px;font-weight:500;color:var(--ink-2);
  padding:4px 12px;border-radius:7px;transition:all .15s
}
.nav a:hover{color:var(--ink);background:rgba(255,255,255,.75)}
.meta-line{font-size:12px;color:var(--ink-3)}

/* 区块标题 */
.sec-head{
  display:flex;align-items:baseline;justify-content:space-between;
  gap:12px;flex-wrap:wrap;margin-bottom:14px
}
.sec-title{font-size:15px;font-weight:650;color:var(--ink);letter-spacing:-.01em}
.sec-sub{font-size:12px;color:var(--ink-3)}
.legend{display:flex;align-items:center;gap:14px;font-size:12px;color:var(--ink-2)}
.legend-item{display:inline-flex;align-items:center;gap:5px}
.ldot{width:7px;height:7px;border-radius:999px;display:inline-block}
.ldot.win{background:var(--win)}
.ldot.deal{background:var(--deal)}

/* 顶部速览卡 */
.lb-grid{
  display:grid;
  grid-template-columns:repeat(5,minmax(0,1fr));
  gap:12px;margin-bottom:24px
}
.lb-card{
  background:var(--surface);border:1px solid var(--border);
  border-radius:var(--radius);padding:16px 16px 14px;
  box-shadow:var(--shadow);
  display:flex;flex-direction:column;gap:4px;
  transition:border-color .15s,transform .15s
}
.lb-card:hover{border-color:#d8dde6;transform:translateY(-1px)}
.lb-top{display:flex;align-items:center;justify-content:space-between;gap:6px}
.lb-dest{font-size:14px;font-weight:600;color:var(--ink);white-space:nowrap}
.lb-code{font-size:11px;color:var(--ink-3);font-weight:500;letter-spacing:.03em}
.lb-price{
  font-size:24px;font-weight:700;letter-spacing:-.03em;
  color:var(--ink);margin:6px 0 2px;line-height:1.15
}
.lb-card.is-deal .lb-price{color:var(--deal)}
.lb-price.na{color:var(--ink-3);font-size:18px;font-weight:500}
.lb-meta{font-size:12px;color:var(--ink-2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.lb-foot{
  display:flex;align-items:center;justify-content:space-between;gap:8px;
  margin-top:10px;padding-top:10px;border-top:1px solid var(--border-subtle)
}
.lb-links{display:flex;align-items:center;gap:10px}
.link-go{
  text-decoration:none;font-size:12px;font-weight:500;color:var(--ink-2);
  transition:color .15s;white-space:nowrap
}
.link-go.primary{color:var(--ink)}
.link-go:hover{color:var(--transit)}

/* 极简微标 */
.tag{
  display:inline-flex;align-items:center;
  font-size:10.5px;font-weight:600;line-height:1;
  padding:3px 6px;border-radius:6px;white-space:nowrap
}
.tag.win{background:var(--win-bg);color:var(--win)}
.tag.deal{background:var(--deal-bg);color:var(--deal)}
.tag.transit{background:var(--transit-bg);color:var(--transit);margin-left:6px}

/* 通用卡片容器 */
.card{
  background:var(--surface);border:1px solid var(--border);
  border-radius:var(--radius);padding:20px 22px;
  box-shadow:var(--shadow);margin-bottom:20px
}
.table-wrap{overflow-x:auto;-webkit-overflow-scrolling:touch}
table{width:100%;border-collapse:collapse;font-size:13px}
th{
  font-size:11.5px;font-weight:500;color:var(--ink-3);
  padding:10px 8px;border-bottom:1px solid var(--border);
  text-align:center;white-space:nowrap
}
th.left,td.left{text-align:left}
th.right,td.right{text-align:right}
td{
  padding:10px 8px;border-bottom:1px solid var(--border-subtle);
  text-align:center;vertical-align:middle
}
tbody tr:last-child td{border-bottom:none}

/* 7×10 去程交叉矩阵 */
table.matrix{min-width:920px;table-layout:fixed}
table.matrix th.row-hd{
  width:92px;text-align:left;position:sticky;left:0;
  background:var(--surface);z-index:2;padding-left:4px
}
table.matrix td.row-hd{
  text-align:left;position:sticky;left:0;
  background:var(--surface);z-index:1;padding-left:4px;white-space:nowrap
}
.city-main{font-size:13.5px;font-weight:600;color:var(--ink)}
.city-code{font-size:11px;color:var(--ink-3);margin-left:4px;font-weight:400}
.th-dest{font-size:13px;font-weight:600;color:var(--ink)}
.th-sub{font-size:11px;color:var(--ink-3);font-weight:400;margin-top:2px}
table.matrix td{padding:5px}
.mcell{
  display:flex;flex-direction:column;align-items:center;justify-content:center;
  text-decoration:none;color:inherit;
  padding:9px 4px;border-radius:10px;
  background:transparent;transition:background .15s
}
.mcell:hover{background:#f1f5f9}
.mcell.deal{background:var(--deal-bg)}
.mcell.deal:hover{background:var(--deal-bg-hover)}
.mcell.win{background:var(--win-bg)}
.mcell.win:hover{background:var(--win-bg-hover)}
.mp{font-size:14.5px;font-weight:700;letter-spacing:-.02em;color:var(--ink);line-height:1.2}
.mcell.deal .mp{color:var(--deal)}
.mcell.win .mp{color:var(--win)}
.md{font-size:11px;color:var(--ink-3);margin-top:3px;line-height:1.2;white-space:nowrap}
.mcell.win .md{color:#be123c;opacity:.75}
.mcell.deal .md{color:#047857;opacity:.75}
.na-cell{color:var(--ink-3);font-size:12px}

/* 双返程并排卡片 */
.return-grid{
  display:grid;
  grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));
  gap:16px;margin-bottom:20px
}
.return-grid .card{margin-bottom:0}
table.compact td{padding:11px 6px}
table.compact th{padding:8px 6px}
.rt-dest{font-size:13.5px;font-weight:600;color:var(--ink);display:inline-flex;align-items:center;white-space:nowrap}
.rt-code{font-size:11px;color:var(--ink-3);font-weight:400;margin-left:5px}
.rt-price{font-size:15px;font-weight:700;letter-spacing:-.01em;color:var(--ink);white-space:nowrap}
.rt-price.win{color:var(--win)}
.rt-price.deal{color:var(--deal)}
.rt-date{font-size:12.5px;color:var(--ink-2);white-space:nowrap}
.rt-days{font-size:11.5px;color:var(--ink-3);margin-left:4px}
.rt-actions{display:inline-flex;align-items:center;justify-content:flex-end;gap:10px}
.inline-tag{margin-left:6px;vertical-align:middle}

/* 底部排期标签与表格 */
.tabs{display:flex;align-items:center;gap:6px;flex-wrap:wrap;margin-bottom:14px}
.tab{
  padding:6px 12px;border-radius:8px;
  border:1px solid var(--border);background:var(--surface);
  color:var(--ink-2);font-size:12.5px;font-weight:500;
  cursor:pointer;transition:all .15s;font-family:inherit
}
.tab:hover{border-color:#cbd5e1;color:var(--ink)}
.tab.active{background:var(--ink);color:#fff;border-color:var(--ink)}
.tab-cnt{opacity:.55;font-size:11.5px;margin-left:3px}
.tab-sep{width:1px;height:18px;background:var(--border);margin:0 4px}
.more-wrap{display:flex;justify-content:center;padding-top:14px}
.btn-more{
  padding:7px 18px;border-radius:8px;
  border:1px solid var(--border);background:var(--surface);
  color:var(--ink-2);font-size:12.5px;font-weight:500;
  cursor:pointer;transition:all .15s;font-family:inherit
}
.btn-more:hover{border-color:#cbd5e1;color:var(--ink);background:#f8fafc}
.detail-row:hover td{background:#fafbfc}
.route-cell{font-size:13.5px;font-weight:500;color:var(--ink);white-space:nowrap}
.route-arrow{color:var(--ink-3);margin:0 5px;font-weight:400}
.wk{color:var(--ink-3);font-size:12px;margin-left:5px}
.detail-empty{padding:36px 12px;color:var(--ink-3);text-align:center;font-size:13px}

/* 页脚 */
.footer{
  text-align:center;color:var(--ink-3);font-size:12px;
  margin-top:28px;padding-top:18px;border-top:1px solid var(--border)
}

/* 响应式 */
@media (max-width:1024px){
  .lb-grid{grid-template-columns:repeat(3,minmax(0,1fr))}
}
@media (max-width:680px){
  .page{padding:20px 14px 48px}
  .lb-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
  .lb-card{padding:14px}
  .lb-price{font-size:21px}
  .card{padding:16px 14px}
  .header-right{align-items:flex-start}
  .nav{width:100%}
  .nav a{flex:1;text-align:center}
  table.compact .hide-sm{display:none}
  .tab-sep{display:none}
}
"""


def e(s) -> str:
    return html_mod.escape(str(s or ""))


def _clean_carrier(airline: str, flight_no: str) -> str:
    """剔除通用的「携程特惠 / 含税低价」占位文字，仅保留有价值的航司或中转信息。"""
    al = (airline or "").strip()
    fn = (flight_no or "").strip()
    if al in GENERIC_AIRLINES:
        al = ""
    if fn in GENERIC_AIRLINES:
        fn = ""
    if al:
        al = al.split("/")[0][:8]
    return f"{al} {fn}".strip()


def _format_update_time(ts: str) -> str:
    s = str(ts or "").strip()
    if len(s) >= 16:
        return s[:16]
    return s


def _render_return_card(
    title: str,
    subtitle: str,
    items: list[dict],
    pinned_group: str = "",
    show_from: bool = False,
) -> str:
    """渲染极简 4 列返程监控卡片（桌面端 2×2 并排，无需横向滚动）。"""
    if not items:
        return ""
    pinned = [r for r in items if pinned_group and r.get("group") == pinned_group]
    rest = [r for r in items if not (pinned_group and r.get("group") == pinned_group)]
    rest.sort(key=lambda x: (x.get("min_price") is None, x.get("min_price") or 999999))
    rest_prices = [x["min_price"] for x in rest if x.get("min_price") is not None]
    rest_min = min(rest_prices) if rest_prices else None

    rows_html = []
    for item in pinned + rest:
        fname = item["from_name"]
        tname = item["to_name"]
        tc = item["to"]
        th = float(item.get("threshold") or 0)
        is_pinned = bool(pinned_group and item.get("group") == pinned_group)
        pin_badge = "<span class='tag transit'>中转</span>" if is_pinned else ""
        if show_from:
            dest_html = (
                f"<span class='rt-dest'>{e(fname)}<span class='route-arrow'>→</span>"
                f"{e(tname)}<span class='rt-code'>{e(tc)}</span>{pin_badge}</span>"
            )
        else:
            dest_html = f"<span class='rt-dest'>{e(tname)}<span class='rt-code'>{e(tc)}</span>{pin_badge}</span>"

        if item.get("min_price") is None:
            rows_html.append(
                "<tr>"
                f"<td class='left'>{dest_html}</td>"
                "<td class='right na-cell'>—</td>"
                f"<td class='right na-cell hide-sm'>≤¥{th:.0f}</td>"
                "<td class='right na-cell'>—</td>"
                "</tr>"
            )
            continue

        mp = float(item["min_price"])
        bdate = (item.get("best_date") or "")[5:]
        deal_days = int(item.get("deal_days") or 0)
        is_win = (not is_pinned) and (rest_min is not None) and (mp == rest_min)
        is_deal = bool(item.get("below_threshold"))

        p_cls = "rt-price num win" if is_win else ("rt-price num deal" if is_deal else "rt-price num")
        badge = ""
        if is_win:
            badge = "<span class='tag win inline-tag'>最低</span>"
        elif is_deal:
            badge = "<span class='tag deal inline-tag'>好价</span>"

        if deal_days > 0:
            days_txt = f"<span class='rt-days num'>· {deal_days}天达标</span>"
        else:
            days_txt = f"<span class='rt-days num'>· ≤¥{th:.0f}</span>"

        curl = item.get("ctrip_url") or "#"
        gurl = item.get("gflights_url") or "#"

        rows_html.append(
            "<tr class='detail-row'>"
            f"<td class='left'>{dest_html}</td>"
            f"<td class='right'><span class='{p_cls}'>¥{mp:.0f}</span>{badge}</td>"
            f"<td class='right hide-sm'><span class='rt-date num'>{e(bdate)}</span>{days_txt}</td>"
            "<td class='right'><span class='rt-actions'>"
            f"<a class='link-go primary' href='{e(curl)}' target='_blank' rel='noopener'>携程 ↗</a>"
            f"<a class='link-go' href='{e(gurl)}' target='_blank' rel='noopener'>Google</a>"
            "</span></td>"
            "</tr>"
        )

    first_col_label = "航线" if show_from else "目的地"
    return (
        "<div class='card'>"
        "<div class='sec-head'>"
        f"<div class='sec-title'>{e(title)}</div>"
        f"<div class='sec-sub'>{e(subtitle)}</div>"
        "</div>"
        "<div class='table-wrap'>"
        "<table class='compact'>"
        "<thead><tr>"
        f"<th class='left'>{first_col_label}</th>"
        "<th class='right'>最低含税</th>"
        "<th class='right hide-sm'>日期 / 达标</th>"
        "<th class='right'>订票</th>"
        "</tr></thead>"
        f"<tbody>{''.join(rows_html)}</tbody>"
        "</table>"
        "</div>"
        "</div>"
    )


def render_html(data: dict) -> str:
    meta = data["meta"]
    origins = data["origins"]
    dests = data["destinations"]
    lb = data["leaderboard"]
    grid = data["matrix_grid"]
    details = data["details_by_dest"]
    extra_routes = data.get("extra_routes") or []
    extra_groups = data.get("extra_groups") or []
    extra_details = data.get("extra_details") or {}

    date_min = meta.get("date_min") or ""
    date_max = meta.get("date_max") or ""
    total_records = meta.get("total_records") or 0
    rolling_days = meta.get("rolling_days") or 90
    query_time = _format_update_time(meta.get("query_time") or "")
    total_records_fmt = f"{int(total_records):,}"

    # 1. 顶部 6 大目的地速览卡片
    lb_cards = []
    for item in sorted(lb, key=lambda x: (x["min_price"] is None, x["min_price"] or 999999)):
        tname = item["to_name"]
        tcode = item["to"]
        th = float(item.get("threshold") or 0)
        if item.get("min_price") is None:
            lb_cards.append(
                "<div class='lb-card'>"
                f"<div class='lb-top'><span class='lb-dest'>{e(tname)}</span><span class='lb-code'>{e(tcode)}</span></div>"
                "<div class='lb-price na'>待更新</div>"
                f"<div class='lb-meta num'>目标 ≤¥{th:.0f}</div>"
                "</div>"
            )
            continue

        is_deal = bool(item.get("below_threshold"))
        card_cls = "lb-card is-deal" if is_deal else "lb-card"
        bfrom = item.get("best_from_name") or ""
        bdate = (item.get("best_date") or "")[5:]
        curl = item.get("ctrip_url") or "#"
        gurl = item.get("gflights_url") or "#"
        deal_tag = "<span class='tag deal'>好价</span>" if is_deal else f"<span class='lb-code num'>≤¥{th:.0f}</span>"

        lb_cards.append(
            f"<div class='{card_cls}'>"
            f"<div class='lb-top'><span class='lb-dest'>{e(tname)}</span><span class='lb-code'>{e(tcode)}</span></div>"
            f"<div class='lb-price num'>¥{item['min_price']:.0f}</div>"
            f"<div class='lb-meta num'>{e(bfrom)}出发 · {e(bdate)}</div>"
            "<div class='lb-foot'>"
            "<div class='lb-links'>"
            f"<a class='link-go primary' href='{e(curl)}' target='_blank' rel='noopener'>携程 ↗</a>"
            f"<a class='link-go' href='{e(gurl)}' target='_blank' rel='noopener'>Google</a>"
            "</div>"
            f"{deal_tag}"
            "</div>"
            "</div>"
        )

    # 2. 去程 7×6 交叉比价矩阵
    col_min: dict[str, float] = {}
    for d in dests:
        dc = d["code"]
        vals = [grid.get(o["code"], {}).get(dc, {}).get("min_price") for o in origins]
        vals = [v for v in vals if v is not None]
        if vals:
            col_min[dc] = min(vals)

    th_cols = "".join(
        f"<th><div class='th-dest'>{e(d['name'])}</div><div class='th-sub num'>{e(d['code'])} · ≤¥{d['threshold']:.0f}</div></th>"
        for d in dests
    )
    matrix_rows = []
    for o in origins:
        oc, oname = o["code"], o["name"]
        tds = [f"<td class='row-hd'><span class='city-main'>{e(oname)}</span><span class='city-code'>{e(oc)}</span></td>"]
        for d in dests:
            dc = d["code"]
            dname = d["name"]
            cell = grid.get(oc, {}).get(dc)
            if not cell:
                tds.append("<td class='na-cell'>—</td>")
                continue
            p = float(cell["min_price"])
            is_win = (dc in col_min and p == col_min[dc])
            is_deal = bool(cell.get("below_threshold"))
            cls = "mcell win" if is_win else ("mcell deal" if is_deal else "mcell")
            bdate = cell["best_date"]
            short_date = bdate[5:]
            carrier = _clean_carrier(cell.get("airline") or "", cell.get("flight_no") or "")
            sub_txt = f"{short_date} · {carrier}" if carrier else short_date
            curl = cell["ctrip_url"]
            tds.append(
                "<td>"
                f"<a class='{cls}' href='{e(curl)}' target='_blank' rel='noopener' "
                f"title='携程查看 {e(oname)}→{e(dname)} {e(bdate)}'>"
                f"<span class='mp num'>¥{p:.0f}</span>"
                f"<span class='md num'>{e(sub_txt)}</span>"
                "</a>"
                "</td>"
            )
        matrix_rows.append("<tr>" + "".join(tds) + "</tr>")

    # 3. 返程四卡片 2×2 并排区域
    return_cards: list[str] = []
    cmb_items = [r for r in extra_routes if r.get("group") in ("return_cmb_bkk", "return_cmb_cn")]
    bkk_cn_items = [r for r in extra_routes if r.get("group") == "return_bkk_cn"]
    hkt_cn_items = [r for r in extra_routes if r.get("group") == "return_hkt_cn"]
    ca_cau_items = [r for r in extra_routes if r.get("group") == "return_ca_cau"]
    other_items = [
        r for r in extra_routes
        if r.get("group") not in ("return_cmb_bkk", "return_cmb_cn", "return_bkk_cn", "return_hkt_cn", "return_ca_cau")
    ]
    if cmb_items:
        return_cards.append(
            _render_return_card(
                "斯里兰卡返程",
                "科伦坡 CMB 出发 · 曼谷与国内 8 口岸",
                cmb_items,
                pinned_group="return_cmb_bkk",
            )
        )
    if bkk_cn_items:
        return_cards.append(
            _render_return_card(
                "曼谷返程",
                "曼谷 BKK / DMK 出发 · 国内 8 口岸",
                bkk_cn_items,
            )
        )
    if hkt_cn_items:
        return_cards.append(
            _render_return_card(
                "普吉岛返程",
                "普吉 HKT 出发 · 国内 6 口岸",
                hkt_cn_items,
            )
        )
    if ca_cau_items:
        return_cards.append(
            _render_return_card(
                "中亚 / 高加索返程",
                "阿拉木图 / 塔什干 / 第比利斯 → 国内",
                ca_cau_items,
                show_from=True,
            )
        )
    if other_items:
        return_cards.append(
            _render_return_card(
                "其余专项返程",
                "自定义监控航线",
                other_items,
                show_from=True,
            )
        )
    return_section_html = f"<section id='returns' class='return-grid'>{''.join(return_cards)}</section>" if return_cards else ""

    # 4. 底部排期标签与数据
    cleaned_extra_groups = [
        {"code": g["code"], "name": str(g["name"]).replace("🔄", "").strip(), "kind": "return"}
        for g in extra_groups
    ]
    tab_items = [{"code": d["code"], "name": d["name"], "kind": "dest"} for d in dests] + cleaned_extra_groups
    all_details = {**details, **extra_details}
    details_json = json.dumps(all_details, ensure_ascii=False)
    dests_json = json.dumps(tab_items, ensure_ascii=False)

    js = f"""
const DETAILS = {details_json};
const DESTS = {dests_json};
const DEFAULT_LIMIT = 15;
let curDest = DESTS.length ? DESTS[0].code : '';
let showAll = false;

function esc(s) {{
  return String(s || '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}}

function weekdayZh(dateStr) {{
  const m = /^(\\d{{4}})-(\\d{{2}})-(\\d{{2}})$/.exec(dateStr || '');
  if (!m) return '';
  const dt = new Date(Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3])));
  const names = ['周日','周一','周二','周三','周四','周五','周六'];
  return names[dt.getUTCDay()];
}}

function renderTabs() {{
  const box = document.getElementById('dtabs');
  let html = '';
  let insertedSep = false;
  for (const d of DESTS) {{
    if (d.kind === 'return' && !insertedSep) {{
      html += `<span class="tab-sep" aria-hidden="true"></span>`;
      insertedSep = true;
    }}
    const cnt = (DETAILS[d.code] || []).length;
    const cls = d.code === curDest ? 'tab active' : 'tab';
    html += `<button class="${{cls}}" onclick="pickDest('${{d.code}}')">${{esc(d.name)}}<span class="tab-cnt num">${{cnt}}</span></button>`;
  }}
  box.innerHTML = html;
}}

function renderDetailTable() {{
  const tbody = document.getElementById('dtbody');
  const moreWrap = document.getElementById('moreWrap');
  const allRows = DETAILS[curDest] || [];
  if (!allRows.length) {{
    tbody.innerHTML = `<tr><td colspan="4" class="detail-empty">暂无报价，等待下一轮自动扫描补充</td></tr>`;
    moreWrap.innerHTML = '';
    return;
  }}
  const rows = showAll ? allRows : allRows.slice(0, DEFAULT_LIMIT);
  tbody.innerHTML = rows.map(r => {{
    const wk = weekdayZh(r.date);
    const pCls = r.below_threshold ? 'rt-price num deal' : 'rt-price num';
    const badge = r.below_threshold ? `<span class="tag deal inline-tag">好价</span>` : '';
    const toLabel = r.to_airport && r.to_airport !== r.to ? `${{esc(r.to_name)}} ${{esc(r.to_airport)}}` : esc(r.to_name);
    return `<tr class="detail-row">
      <td class="left route-cell">${{esc(r.from_name)}}<span class="route-arrow">→</span>${{toLabel}}</td>
      <td class="left num">${{esc(r.date)}}<span class="wk">${{wk}}</span></td>
      <td class="right"><span class="${{pCls}}">¥${{Math.round(r.price)}}</span>${{badge}}</td>
      <td class="right"><span class="rt-actions">
        <a class="link-go primary" href="${{esc(r.ctrip_url)}}" target="_blank" rel="noopener">携程 ↗</a>
        <a class="link-go" href="${{esc(r.gflights_url)}}" target="_blank" rel="noopener">Google</a>
      </span></td>
    </tr>`;
  }}).join('');

  if (allRows.length > DEFAULT_LIMIT) {{
    const label = showAll ? '收起列表' : `展开全部 ${{allRows.length}} 条`;
    moreWrap.innerHTML = `<button class="btn-more" onclick="toggleMore()">${{label}}</button>`;
  }} else {{
    moreWrap.innerHTML = '';
  }}
}}

function pickDest(code) {{
  curDest = code;
  showAll = false;
  renderTabs();
  renderDetailTable();
}}

function toggleMore() {{
  showAll = !showAll;
  renderDetailTable();
}}

if (curDest) {{
  renderTabs();
  renderDetailTable();
}}
"""

    nav_returns = "<a href='#returns'>返程监控</a>" if return_cards else ""

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>特价机票雷达 · {len(origins)}出发地 × {len(dests)}目的地</title>
<style>{CSS}</style>
</head>
<body>
<div class="page">
  <header class="header">
    <div>
      <div class="title-row">
        <h1>特价机票雷达</h1>
        <span class="live-pill num"><span class="dot-live"></span>未来 {rolling_days} 天 · {e(date_min)} ~ {e(date_max)}</span>
      </div>
      <div class="header-sub">{len(origins)} 出发地 × {len(dests)} 目的地单程含税最低价 · 含东南亚、中亚与高加索返程</div>
    </div>
    <div class="header-right">
      <nav class="nav">
        <a href="#matrix">去程矩阵</a>
        {nav_returns}
        <a href="#schedule">日期排期</a>
      </nav>
      <div class="meta-line num">{total_records_fmt} 条报价 · 更新于 {e(query_time)}</div>
    </div>
  </header>

  <section class="lb-grid" aria-label="各目的地最低价">
    {''.join(lb_cards)}
  </section>

  <section id="matrix" class="card">
    <div class="sec-head">
      <div class="sec-title">去程交叉比价矩阵</div>
      <div class="legend">
        <span class="legend-item"><span class="ldot win"></span>本列最低</span>
        <span class="legend-item"><span class="ldot deal"></span>低于阈值</span>
        <span class="sec-sub">点击价格直达携程</span>
      </div>
    </div>
    <div class="table-wrap">
      <table class="matrix">
        <thead>
          <tr><th class="row-hd">出发地</th>{th_cols}</tr>
        </thead>
        <tbody>
          {''.join(matrix_rows)}
        </tbody>
      </table>
    </div>
  </section>

  {return_section_html}

  <section id="schedule" class="card">
    <div class="sec-head">
      <div class="sec-title">低价日期排期</div>
      <div class="sec-sub">按含税单程价升序 · Top 45</div>
    </div>
    <div class="tabs" id="dtabs"></div>
    <div class="table-wrap">
      <table class="compact">
        <thead>
          <tr>
            <th class="left">航线</th>
            <th class="left">出发日期</th>
            <th class="right">含税单程</th>
            <th class="right">比价</th>
          </tr>
        </thead>
        <tbody id="dtbody"></tbody>
      </table>
    </div>
    <div class="more-wrap" id="moreWrap"></div>
  </section>

  <footer class="footer">GitHub Actions 每日自动更新 6 次 · 经济舱单程含税参考价，实际以出票页为准</footer>
</div>
<script>{js}</script>
</body>
</html>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results-file", required=True)
    ap.add_argument("--out-dir", default="docs/data")
    args = ap.parse_args()

    rf = Path(args.results_file).expanduser()
    if not rf.exists():
        print(f"results file {rf} not found, skipping")
        return
    payload = json.loads(rf.read_text(encoding="utf-8"))
    if not payload.get("ok"):
        print("payload not ok, skipping")
        return

    out = Path(args.out_dir) / "report.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_html(payload["data"]), encoding="utf-8")
    print(f"Matrix Report → {out}")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print(traceback.format_exc(), file=sys.stderr)
        sys.exit(1)
