const $ = id => document.getElementById(id);
const trMoney = new Intl.NumberFormat("tr-TR",{style:"currency",currency:"TRY",maximumFractionDigits:0});
const trNumber = new Intl.NumberFormat("tr-TR",{maximumFractionDigits:2});
const trDate = new Intl.DateTimeFormat("tr-TR",{day:"numeric",month:"short"});
const number = value => trNumber.format(value);
const money = value => trMoney.format(value);
const dateLabel = date => trDate.format(new Date(date+"T12:00:00"));
let uploaded = null;
let data = null;
let pending = null;

function element(tag,className,text) {
  const node = document.createElement(tag);
  if(className) node.className=className;
  if(text!==undefined) node.textContent=text;
  return node;
}

function chart(target,items,valueLabel,formatter) {
  target.replaceChildren();
  if(!items.length) return;
  const maximum=Math.max(1,...items.map(item=>item.value));
  const axis=element("div","axis");
  [maximum,maximum/2,0].forEach(value=>axis.append(element("span",null,formatter(value))));
  const plot=element("div","plot"), grid=element("div","grid"), bars=element("div","bars");
  for(let index=0;index<3;index++) grid.append(element("i"));
  const step=Math.max(1,Math.ceil(items.length/7));
  items.forEach((item,index)=>{
    const slot=element("div","bar-slot"), bar=element("span","bar");
    bar.style.height=Math.max(1,item.value/maximum*100)+"%";
    bar.title=item.label+" · "+formatter(item.value);
    slot.append(bar);
    if(index%step===0||index===items.length-1) slot.append(element("small",null,item.label));
    bars.append(slot);
  });
  plot.append(grid,bars);target.append(axis,plot);
  target.setAttribute("role","img");
  target.setAttribute("aria-label",valueLabel+". "+items.map(item=>item.label+": "+formatter(item.value)).join(", "));
}

function rankings(target,items,formatter) {
  target.replaceChildren();
  if(!items.length){target.append(element("p","note","Bu seçim için kayıt bulunamadı."));return;}
  const maximum=Math.max(1,...items.map(item=>item.value));
  for(const item of items){
    const row=element("div","rank-item"),label=element("div","rank-label"),track=element("div","track"),fill=element("span");
    label.append(element("strong",null,item.name),element("span",null,formatter(item.value)));
    fill.style.width=item.value/maximum*100+"%";track.append(fill);row.append(label,track);target.append(row);
  }
}

function render(result) {
  data=result;
  $("content").hidden=false;$("source").textContent=result.source;
  const m=result.metrics;
  $("period").textContent=dateLabel(m.start)+" – "+dateLabel(m.end)+" · "+number(m.days)+" gün";
  $("revenue").textContent=money(m.revenue);$("quantity").textContent=number(m.quantity);
  $("daily-average").textContent=number(m.daily_average)+" adet";$("days").textContent=number(m.days)+" gün";
  $("product-count").textContent=number(m.product_count)+" farklı ürün";
  const select=$("product");select.replaceChildren(new Option("Tüm ürünler",""));
  result.products.forEach(p=>select.add(new Option(p.name,p.name)));
  select.value=result.selected_product||"";
  chart($("revenue-chart"),result.daily.slice(-30).map(row=>({label:dateLabel(row.date),value:row.revenue})),"Son 30 günün cirosu",money);
  rankings($("products"),result.products.slice(0,6).map(p=>({name:p.name,value:p.quantity})),value=>number(value)+" adet");
  const weekdays=$("weekdays"),peak=Math.max(...result.weekdays.map(day=>day.quantity));weekdays.replaceChildren();
  result.weekdays.forEach(day=>{const card=element("div","weekday-card"+(day.quantity===peak?" peak":""));card.append(element("span",null,day.name),element("strong",null,number(day.quantity)));weekdays.append(card);});
  const q=result.quality;
  $("quality-summary").replaceChildren();
  [["Ham kayıt",q.raw],["Geçerli kayıt",q.valid],["Geçersiz kayıt",q.invalid],["Tekrar / çakışma",q.duplicates+q.conflicts]].forEach(([label,value])=>{
    const item=element("div","quality-item");item.append(element("span",null,label),element("strong",null,number(value)));$("quality-summary").append(item);
  });
  $("missing-note").textContent=m.missing_days?number(m.missing_days)+" günde satış kaydı yok. Bu günler analizde sıfır satış kabul edildi. Eksik veri aktarımı varsa tahminler etkilenebilir.":"Tarih aralığındaki her gün için satış kaydı var.";
  const f=result.forecast;
  $("forecast-subtitle").textContent=(result.selected_product||"Tüm ürünler")+" · satış adedi";
  $("forecast-empty").hidden=f.available;$("forecast-content").hidden=!f.available;
  if(!f.available){$("forecast-empty").textContent=f.message;return;}
  $("winner").textContent=f.winner==="random_forest"?"Model: Random Forest (daha düşük test hatası)":"Model: Geçen hafta yöntemi (daha düşük test hatası)";
  chart($("future-chart"),f.future.map(row=>({label:dateLabel(row.date),value:row.amount})),"Gelecek yedi günün talep tahmini",value=>number(Math.round(value))+" adet");
  $("forecast-total").textContent=number(f.future.reduce((sum,item)=>sum+item.amount,0))+" adet";
  $("future-table").replaceChildren();
  f.future.forEach(row=>{const tr=element("tr");[dateLabel(row.date),number(row.model),number(row.baseline),number(row.amount)].forEach(value=>tr.append(element("td",null,value)));$("future-table").append(tr);});
  $("rf-mae").textContent=number(f.model.mae);$("rf-rmse").textContent=number(f.model.rmse);
  $("base-mae").textContent=number(f.baseline.mae);$("base-rmse").textContent=number(f.baseline.rmse);
  $("training").replaceChildren(element("span",null,"İlk eğitim: "+f.train_days+" gün"),element("span",null,"Test: "+f.test_days+" gün"));
  $("holdout").replaceChildren();
  f.holdout.forEach(row=>{const tr=element("tr");[dateLabel(row.date),number(row.actual),number(row.model),number(row.baseline)].forEach(value=>tr.append(element("td",null,value)));$("holdout").append(tr);});
  rankings($("importance"),f.importance.slice(0,5),value=>"%"+number(value));
}

async function load(product=null) {
  if(pending) pending.abort();
  const controller=new AbortController();pending=controller;
  $("status").textContent="Veri hazırlanıyor ve model hesaplanıyor…";$("error").hidden=true;
  $("product").disabled=true;$("demo").disabled=true;$("file").disabled=true;
  try{
    const response=uploaded===null
      ?await fetch("/api/demo"+(product?"?product="+encodeURIComponent(product):""),{signal:controller.signal})
      :await fetch("/api/analyze",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({csv_text:uploaded,product}),signal:controller.signal});
    const result=await response.json();
    if(!response.ok) throw new Error(typeof result.detail==="string"?result.detail:"Veri analizi tamamlanamadı.");
    if(controller.signal.aborted)return;
    render(result);$("status").textContent="Analiz tamamlandı.";
  }catch(error){
    if(!controller.signal.aborted){$("error").textContent=error.message;$("error").hidden=false;$("status").textContent="";$("content").hidden=true;}
  }finally{
    if(pending===controller){$("product").disabled=false;$("demo").disabled=false;$("file").disabled=false;pending=null;}
  }
}

$("demo").addEventListener("click",()=>{uploaded=null;$("file").value="";void load();});
$("file").addEventListener("change",async event=>{
  const file=event.target.files[0];if(!file)return;
  if(file.size>8_000_000){$("error").textContent="CSV dosyası en fazla 8 MB olabilir.";$("error").hidden=false;return;}
  uploaded=await file.text();void load();
});
$("product").addEventListener("change",event=>void load(event.target.value||null));
void load();
