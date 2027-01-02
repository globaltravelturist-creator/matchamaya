(()=>{"use strict";
 const root=document.querySelector("[data-taste-finder]");if(!root)return;
 const data={"es":{"ideas":["Matcha con agua","Latte de matcha con leche o bebida vegetal","Matcha con limón y agua","Latte de matcha con vainilla"],"temps":["Caliente","Con hielo"],"sweet":["Sin azúcar añadido","Un toque de dulzor"],"anchors":["clasico","latte-caliente","latte-frio"],"linklabels":["Ver la receta de matcha clásico","Ver la receta de latte caliente","Ver la receta de latte frío"],"baseLinklabels":["Ver la receta base de matcha","Ver la receta base del latte","Ver la receta base del latte"],"tips":["Tamiza el matcha y mézclalo primero con una parte del agua hasta que no quede polvo seco; añade el resto y bate de forma uniforme.","Prepara primero la base de matcha con agua; calienta la leche sin que hierva y, si quieres, espúmala antes de añadir la base.","Deja que la base de matcha se enfríe un poco antes de verterla sobre el hielo y la leche fría; mezcla y sírvelo pronto."]},"pt":{"ideas":["Matcha com água","Latte de matcha com leite ou bebida vegetal","Matcha com limão e água","Latte de matcha com baunilha"],"temps":["Quente","Com gelo"],"sweet":["Sem açúcar adicionado","Um toque de doçura"],"anchors":["cha-classico","latte-quente","latte-gelado"],"linklabels":["Ver a receita de matcha clássico","Ver a receita de latte quente","Ver a receita de latte gelado"],"baseLinklabels":["Ver a receita base de matcha","Ver a receita base do latte","Ver a receita base do latte"],"tips":["Peneire o matcha e misture primeiro com parte da água até não restar pó seco; junte o restante e bata até ficar homogêneo.","Prepare primeiro a base de matcha com água; aqueça o leite sem ferver e, se quiser, faça espuma antes de juntar a base.","Deixe a base de matcha amornar antes de despejá-la sobre o gelo e o leite gelado; misture e sirva logo."]}};
 const lang=document.documentElement.lang.toLowerCase(),t=lang==="es"?data.es:lang==="pt-br"?data.pt:null;if(!t)return;
 const form=root.querySelector("form"),idea=root.querySelector("[data-taste-idea]"),style=root.querySelector("[data-taste-style]"),adapt=root.querySelector("[data-taste-adapt]"),tip=root.querySelector("[data-taste-tip]"),link=root.querySelector("[data-taste-link]"),details=root.querySelector("details");
 if(!form||!idea||!style||!adapt||!tip||!link||!details)return;
 const get=name=>Number(form.querySelector("input[name='"+name+"']:checked")?.value);
 let previous=-1;
 function update(){
  const f=get("taste-flavor"),c=get("taste-temp"),s=get("taste-sweet");
  if(![0,1,2,3].includes(f)||![0,1].includes(c)||![0,1].includes(s))return;
  const latte=f===1||f===3,idx=latte?(c?2:1):0,variant=f===2||f===3||(!latte&&c===1);
  idea.textContent=t.ideas[f];style.textContent=t.temps[c]+" · "+t.sweet[s];adapt.hidden=!variant;
  if(previous!==idx)details.open=false;
  tip.textContent=t.tips[idx];link.setAttribute("href","#"+t.anchors[idx]);link.textContent=(variant?t.baseLinklabels:t.linklabels)[idx];previous=idx;
 }
 form.addEventListener("change",update);form.addEventListener("submit",e=>e.preventDefault());update();root.hidden=false;
})();
