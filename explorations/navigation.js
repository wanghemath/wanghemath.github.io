// Keep the chapter selector in sync when a reader returns with the Back button.
const navigation=document.getElementById('menu')
if(navigation){
 const syncMenu=()=>{navigation.value=document.body.dataset.page}
 syncMenu()
 navigation.addEventListener('change',()=>{
  const target=navigation.value
  syncMenu()
  location.href=target
 })
 window.addEventListener('pageshow',syncMenu)
}

// Bookmarks made before the article had its own directory.
function followBookmark(){
 const landing=document.body.classList.contains('landing')
 if(!landing && document.body.dataset.chapter!=='0')return
 const fragment=location.hash.slice(1)
 const base=landing?'network-mathematics/':''
 let target
 if(/^[1-8]$/.test(fragment))target='chapter-'+fragment+'.html'
 else if(fragment==='paper')target='chapter-8.html'
 else if(fragment==='sources')target='references.html'
 else if(/^(references|ref-[1-9][0-9]*)$/.test(fragment))target='references.html'
 else if(landing && /^(home|toc-title|f0)$/.test(fragment))target='index.html'
 if(target){
  const hash=/^([1-8]|paper|sources)$/.test(fragment)?'':location.hash
  location.replace(base+target+location.search+hash)
 }
}
window.addEventListener('hashchange',followBookmark)
followBookmark()

// A link back from the article opens its collection, even after browser history restoration.
function revealCollection(){
 const collection=document.getElementById(location.hash.slice(1))
 if(collection?.matches('#collections details'))collection.open=true
}
window.addEventListener('pageshow',revealCollection)
window.addEventListener('hashchange',revealCollection)
revealCollection()
