// Lo script della pagina /aggiornamenti/, fuori dall'HTML perché la CSP non ammette script inline (25/12/2026, #7673).
// Senza script il modulo parte lo stesso, e il server rimanda qui con l'ancora dell'esito.
(function(){
  var d=document, modulo=d.getElementById('modulo'), campo=d.getElementById('f-email'), invia=d.getElementById('invia');
  function mostra(id,motivo){
    [].forEach.call(modulo.querySelectorAll('.esito'),function(e){e.classList.remove('visibile')});
    var e=d.getElementById(id); if(!e) return;
    if(motivo) e.querySelector('[data-motivo]').textContent=motivo;
    e.classList.add('visibile'); modulo.classList.toggle('spedito',id==='inviato');
    e.focus({preventScroll:true}); e.scrollIntoView({block:'center',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});
  }
  if(location.hash==='#inviato') modulo.classList.add('spedito');
  modulo.addEventListener('submit',function(ev){
    if(!window.fetch||!window.FormData) return;
    ev.preventDefault();
    if(!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(campo.value.trim())){mostra('errore','L\'email sembra incompleta: controllala e riprova.');campo.focus();return}
    invia.disabled=true; invia.firstChild.nodeValue='Invio in corso ';
    fetch(modulo.action,{method:'POST',body:new FormData(modulo),headers:{'Accept':'application/json'}}).then(function(r){
      if(r.status===202) mostra('inviato');
      else if(r.status===429) mostra('troppi');
      else if(r.status===400) mostra('errore','Il server non riconosce questa email: controllala e riprova.');
      else mostra('errore','Qualcosa non ha funzionato dalla parte del server. Riprova fra qualche minuto.');
    }).catch(function(){
      mostra('errore','Non riesco a raggiungere il server: controlla la connessione e riprova.');
    }).then(function(){invia.disabled=false; invia.firstChild.nodeValue='Mandami le novità '});
  });
})();
