"use strict";
const $ = id => document.getElementById(id);
const n = x => x.toLocaleString("zh-CN");
const pct = x => x == null ? "—" : x.toFixed(2) + "%";
const metric = (label,v,sub) => "<div><span>"+label+"</span><b>"+v+"</b><small>"+sub+"</small></div>";
const names = ["准时送达", "晚 1–3 天", "晚 4–7 天", "晚 8 天及以上"];
let mode = "all";
function render() {
  const match = r => r.basket === $("basket").value && r.threshold === Number($("threshold").value);
  const summaries = data.summary.filter(match);
  const full = summaries.find(r => r.timing === "all");
  const after = summaries.find(r => r.timing === "after");
  const s = mode === "all" ? full : after;
  const late = 100*s.late_low/s.late_count, on = 100*s.on_low/s.on_count;
  $("summary").innerHTML = [
    metric("逾期订单低分率", pct(late), n(s.late_low)+" 笔低分 / "+n(s.late_count)+" 笔"),
    metric("准时订单低分率", pct(on), n(s.on_low)+" 笔低分 / "+n(s.on_count)+" 笔"),
    metric("低分率相差", (late-on).toFixed(2)+'<em> 个百分点</em>', "有评价的订单共 "+n(s.late_count+s.on_count)+" 笔")
  ].join("");
  const rows = data.bands.filter(match);
  $("bands").innerHTML = names.map((title,band)=>{
    const series = ["all","after"].map(timing=>{
      const r = rows.find(x => x.band === band && x.timing === timing);
      return '<div class="series '+timing+'" data-on="'+(timing===mode)+'" aria-label="'+(timing==="all"?"全部评价":"签收后评价")+'"><i><b style="width:'+r.low_pct+'%"></b></i><span>'+pct(r.low_pct)+'</span><span>'+n(r.low)+' / '+n(r.orders)+'</span></div>';
    }).join("");
    return '<div class="band"><strong>'+title+'</strong><div>'+series+'</div></div>';
  }).join("");
  const early = full.late_count-after.late_count;
  $("mix").textContent = "条形从 0% 到 100%。加粗数值对应上方所选评价时间。当前订单范围内，有 "+n(early)+" 笔逾期订单在签收前已回复评价，占逾期评价的 "+pct(100*early/full.late_count)+"。";
  $("takeaway").innerHTML = "<strong>为什么要看评价时间？</strong> 保留全部评价时，逾期订单低分率为 "+pct(100*full.late_low/full.late_count)+"。只看签收后回复的评价时为 "+pct(100*after.late_low/after.late_count)+"，此时留下的逾期订单仅占原来的 "+pct(100*after.late_count/full.late_count)+"。这是样本构成发生变化的结果。";
  const row = (title,a,b) => "<tr><td>"+title+"</td><td>"+pct(a)+"</td><td>"+pct(b)+'</td><td class="mark">'+(a-b).toFixed(2)+"</td></tr>";
  $("adjusted").innerHTML = row("直接比较",late,on)+row("同结构加权",s.std_late_pct,s.std_on_pct);
  $("coverage").textContent = "共 "+s.matched_cells+" 个可比较分组，覆盖 "+n(s.matched_late)+" 笔逾期和 "+n(s.matched_on)+" 笔准时订单，保留逾期样本的 "+pct(100*s.matched_late/s.late_count)+"。低覆盖率时需谨慎外推。";
}
const a=data.audit[0];
$("audit").innerHTML = "<p>原表 "+n(a.total_orders)+" 笔订单中，"+n(a.delivered_status)+" 笔标记为已签收。检查日期与明细后剩下 "+n(a.valid_deliveries)+" 笔，其中 "+n(a.reviewed)+" 笔有评价。</p>"+
  "<p>如果将商品明细和评价直接连接，会产生 "+n(a.naive_join_rows)+" 行。先按订单汇总商品，再为每笔订单保留最近一次回复，避免重复计数。有 "+n(a.multiple_reviews)+" 笔含多次评价。</p>"+
  "<p>按时间戳会判定 "+n(a.late_timestamp)+" 笔逾期，其中 "+n(a.due_day)+" 笔在承诺日当天送达。按自然日计算，"+n(a.late_calendar)+" 笔逾期，占全部有效签收订单的 "+pct(100*a.late_calendar/a.valid_deliveries)+"。</p>";
document.querySelectorAll("[data-mode]").forEach(b=>b.addEventListener("click",()=>{
  mode=b.dataset.mode;
  document.querySelectorAll("[data-mode]").forEach(btn=>btn.setAttribute("aria-pressed",String(btn===b)));
  render();
}));
$("basket").addEventListener("change",render);
$("threshold").addEventListener("change",render);
render();
