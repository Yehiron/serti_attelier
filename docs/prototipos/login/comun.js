/* Solo para el prototipo: cualquier usuario y contraseña pasan al código.
   La contraseña «mal» muestra el error. ?paso=2 y ?estado=error abren esas vistas. */
const $=s=>document.querySelector(s),q=new URLSearchParams(location.search)
const ir=n=>{$('#paso1').hidden=n!==1;$('#paso2').hidden=n!==2;$('#atras').hidden=n!==2;if($('#olvido'))$('#olvido').hidden=n!==1;if(!q.has('foto'))$(n===1?'#usuario':'#codigo').focus()}
const error=v=>{$('#error').hidden=!v;for(const i of [$('#usuario'),$('#clave')])v?i.setAttribute('aria-invalid','true'):i.removeAttribute('aria-invalid')}
$('#paso1').addEventListener('submit',e=>{e.preventDefault();if($('#clave').value==='mal'){error(true);$('#clave').select();return}error(false);ir(2)})
$('#paso2').addEventListener('submit',e=>{e.preventDefault();$('#paso2 .boton').textContent='Listo, entrarías al panel'})
$('#atras').addEventListener('click',()=>ir(1))
$('.ver').addEventListener('click',e=>{const c=$('#clave'),v=c.type==='password';c.type=v?'text':'password';e.target.textContent=v?'Ocultar':'Mostrar';e.target.setAttribute('aria-pressed',v)})
$('#codigo').addEventListener('input',e=>{e.target.value=e.target.value.replace(/\D/g,'').slice(0,6)})
if(q.get('estado')==='error'){$('#usuario').value='serti';error(true)}
ir(q.get('paso')==='2'?2:1)
