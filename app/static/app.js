const $=s=>document.querySelector(s), app=$("#app");
const names={home:"Обзор",products:"Товары",suppliers:"Поставщики",prices:"Сравнение цен",alerts:"Остатки и предупреждения"};
const rub=n=>new Intl.NumberFormat("ru-RU",{style:"currency",currency:"RUB",maximumFractionDigits:0}).format(n);
async function get(url){let r=await fetch(url);if(!r.ok)throw Error("Ошибка сервера: "+r.status);return r.json()}
function table(head,rows){return `<div class="panel"><table><thead><tr>${head.map(x=>`<th>${x}</th>`).join("")}</tr></thead><tbody>${rows||'<tr><td colspan="8">Нет данных</td></tr>'}</tbody></table></div>`}
async function show(page="home"){
 document.querySelectorAll("aside button").forEach(b=>b.classList.toggle("selected",b.dataset.page===page));$("#heading").textContent=names[page];
 try{
 if(page==="home"){let [d,p,a]=await Promise.all([get("/api/dashboard"),get("/api/products"),get("/api/alerts")]);
 app.innerHTML=`<div class="welcome"><h2>Добро пожаловать!</h2><p>Сводка по товарам, поставщикам и закупочным ценам.</p></div>
 <div class="stats">${[['Товаров',d.products],['Поставщиков',d.suppliers],['Предложений',d.offers],['Низкий остаток',d.low_stock]].map(x=>`<div class="card"><small>${x[0]}</small><div class="num">${x[1]}</div></div>`).join("")}</div>
 <h3>Каталог товаров</h3>${table(["SKU","НАЗВАНИЕ","КАТЕГОРИЯ","ОСТАТОК","ЛУЧШАЯ ЦЕНА"],p.map(x=>`<tr><td>${x.sku}</td><td>${x.name}</td><td>${x.category}</td><td>${x.stock}</td><td>${x.best_price==null?"—":rub(x.best_price)}</td></tr>`).join(""))}
 <h3>Требуют внимания</h3>${table(["АРТИКУЛ","ТОВАР","ОСТАТОК","МИНИМУМ"],a.map(x=>`<tr><td>${x.sku}</td><td>${x.name}</td><td>${x.stock}</td><td>${x.min_stock}</td></tr>`).join(""))}`;
 }
 if(page==="products"){let p=await get("/api/products");app.innerHTML=`<h3>Каталог товаров</h3><input id="q" placeholder="Поиск по названию или SKU"><button class="action" id="add">Добавить товар</button><div id="list"></div><div class="panel"><h3>Импорт прайса CSV</h3><p class="muted">Формат: sku,supplier,price</p><input type="file" id="csv" accept=".csv"><button class="action" id="upload">Загрузить</button><p id="result"></p></div>`;
 const draw=items=>$("#list").innerHTML=table(["SKU","НАЗВАНИЕ","КАТЕГОРИЯ","ОСТАТОК","МИНИМУМ","ЛУЧШАЯ ЦЕНА"],items.map(x=>`<tr><td>${x.sku}</td><td>${x.name}</td><td>${x.category}</td><td>${x.stock}</td><td>${x.min_stock}</td><td>${x.best_price==null?"—":rub(x.best_price)}</td></tr>`).join(""));
 draw(p);$("#q").oninput=e=>draw(p.filter(x=>(x.name+x.sku).toLowerCase().includes(e.target.value.toLowerCase())));
 $("#add").onclick=async()=>{let sku=prompt("Артикул SKU");if(!sku)return;let name=prompt("Название товара");if(!name)return;try{await fetch("/api/products",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({sku,name})});show("products")}catch(e){alert(e.message)}};
 $("#upload").onclick=async()=>{let f=$("#csv").files[0];if(!f){alert("Выберите CSV-файл");return}let fd=new FormData();fd.append("file",f);let r=await fetch("/api/import",{method:"POST",body:fd});let j=await r.json();$("#result").textContent=r.ok?`Обновлено: ${j.updated}; пропущено: ${j.skipped.length}`:(j.detail||"Ошибка импорта");};
 }
 if(page==="suppliers"){let s=await get("/api/suppliers");app.innerHTML="<h3>Поставщики</h3>"+table(["НАЗВАНИЕ","ПРЕДЛОЖЕНИЙ"],s.map(x=>`<tr><td>${x.name}</td><td>${x.offer_count}</td></tr>`).join(""))}
 if(page==="prices"){let p=await get("/api/prices");app.innerHTML="<h3>Сравнение закупочных цен</h3>"+table(["ТОВАР","ПРЕДЛОЖЕНИЯ","ЛУЧШАЯ ЦЕНА","РАЗНИЦА"],p.map(x=>`<tr><td>${x.product}</td><td>${x.offers.map(o=>o.supplier+": "+rub(o.price)).join("<br>")}</td><td><b>${rub(x.best_price)}</b></td><td>${rub(x.spread)}</td></tr>`).join(""))}
 if(page==="alerts"){let a=await get("/api/alerts");app.innerHTML="<h3>Контроль остатков</h3>"+table(["SKU","ТОВАР","ОСТАТОК","МИНИМУМ"],a.map(x=>`<tr><td>${x.sku}</td><td>${x.name}</td><td>${x.stock}</td><td>${x.min_stock}</td></tr>`).join(""))}
 }catch(e){app.innerHTML=`<div class="panel"><b>Не удалось загрузить данные</b><p>${e.message}</p><p>Проверьте, что окно сервера не закрыто.</p></div>`}
}
document.querySelectorAll("aside button").forEach(b=>b.onclick=()=>show(b.dataset.page));show();
