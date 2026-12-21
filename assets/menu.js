(function(){
  var S=document.currentScript.src,A=function(p){return new URL(p,S).href},ROOT=new URL("../",S).href;
  var ITEMS=[["home",""],["bio","bio/"],["works","trabalhos/"],["books","books/"],["blog","blog/"],["store","store/"],["studio","studio/"],["projects","projetos/"],["collabs","collabs/"],["hi","contato/"]];
  var ON={home:1,blog:1}; /* para ativar um item, basta acrescentar aqui, ex.: bio:1 */
  var T={pt:{home:"Home",bio:"Bio",works:"Trabalhos",blog:"Blog",store:"Store",studio:"Studio",projects:"Projetos",collabs:"Collabs",hi:"Mande oi",menu:"Menu",close:"Fechar menu",soon:"em breve"},
         en:{home:"Home",bio:"Bio",works:"Works",blog:"Blog",store:"Store",studio:"Studio",projects:"Projects",collabs:"Collabs",hi:"Say hi",menu:"Menu",close:"Close menu",soon:"coming soon"}};
  var nav=document.createElement("nav");nav.className="sjm";
  nav.innerHTML='<div class="sjm-top"><button type="button" class="sjm-logo" aria-expanded="false" aria-controls="sjm-body"><img alt="Salve Jack" src="'+A("img/logo-menu.png")+'"></button><div class="sjm-lang"><button type="button" data-l="en">EN</button><button type="button" data-l="pt">PT</button></div></div><div class="sjm-body" id="sjm-body"><ul class="sjm-list"></ul><div class="sjm-end"><button type="button" class="sjm-close"><img alt="" src="'+A("img/flecha-fechar-menu.png")+'"></button></div></div>';
  var list=nav.querySelector(".sjm-list"),logo=nav.querySelector(".sjm-logo"),closeBtn=nav.querySelector(".sjm-close"),labels={};
  var here=location.href.split(/[?#]/)[0].replace(/index\.html$/,"");
  ITEMS.forEach(function(it,i){
    var k=it[0],li=document.createElement("li"),e;
    if(ON[k]){e=document.createElement("a");e.href=ROOT+it[1];if(here===ROOT+it[1])e.setAttribute("aria-current","page")}
    else{e=document.createElement("span");e.className="off";e.setAttribute("aria-disabled","true")}
    e.className+=" sjm-item";e.style.setProperty("--i",i);
    if(k==="books")e.innerHTML='<span class="d">Books &amp; Zines</span><span class="m">Books/Zines</span>';
    else labels[k]=e;
    li.appendChild(e);list.appendChild(li);
  });
  function setLang(l){
    Object.keys(labels).forEach(function(k){labels[k].textContent=T[l][k];if(!ON[k])labels[k].title=T[l].soon});
    logo.setAttribute("aria-label",T[l].menu);closeBtn.setAttribute("aria-label",T[l].close);
    nav.lang=l==="en"?"en":"pt-BR";
    nav.querySelectorAll("[data-l]").forEach(function(b){b.setAttribute("aria-pressed",b.getAttribute("data-l")===l)});
    try{localStorage.setItem("sj-lang",l)}catch(e){}
  }
  var L="pt";try{L=localStorage.getItem("sj-lang")||((navigator.language||"").toLowerCase().indexOf("en")===0?"en":"pt")}catch(e){}
  setLang(L==="en"?"en":"pt");
  nav.querySelectorAll("[data-l]").forEach(function(b){b.addEventListener("click",function(){setLang(b.getAttribute("data-l"))})});
  function setOpen(o){nav.classList.toggle("open",o);logo.setAttribute("aria-expanded",o);document.documentElement.classList.toggle("sjm-lock",o)}
  nav.querySelector(".sjm-top").addEventListener("click",function(e){if(e.target.closest(".sjm-lang"))return;setOpen(!nav.classList.contains("open"))});
  closeBtn.addEventListener("click",function(){setOpen(false);logo.focus()});
  document.addEventListener("keydown",function(e){if(e.key==="Escape"&&nav.classList.contains("open")){setOpen(false);logo.focus()}});
  document.body.insertBefore(nav,document.body.firstChild);
  /* loader */
  var root=document.documentElement;
  if(root.classList.contains("ld-on")){
    var l=document.createElement("div"),im=function(c,f){return '<img class="'+c+'" alt="" src="'+A("img/"+f)+'">'};
    l.className="loader";l.setAttribute("aria-hidden","true");
    l.innerHTML='<div class="ld">'+im("b","loader-base.png")+'<div class="rc">'+im("s","loader-rays.png")+im("a","loader-rays.png")+im("c","loader-rays.png")+'</div>'+im("t","loader-rabbit.png")+im("g","loader-rabbit.png")+'</div>';
    document.body.appendChild(l);
    var t0=Date.now(),done=function(){
      setTimeout(function(){l.classList.add("out");setTimeout(function(){root.classList.remove("ld-on")},380);try{sessionStorage.setItem("sj-ld","1")}catch(e){}},Math.max(0,450-(Date.now()-t0)));
    };
    if(document.readyState==="complete")done();else addEventListener("load",done);
  }
})();
