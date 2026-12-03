import io, sys
P='index.html'
s=io.open(P,encoding='utf-8').read()
orig=s
old="""  function pull(){
    fetch('data.json?_='+Date.now(),{cache:'no-store'})
      .then(r=>{ if(!r.ok) throw 0; return r.json(); })
      .then(d=>{ try{ paint(d); }catch(e){ console.warn('paint',e); } })
      .catch(()=>{ const t=document.getElementById('liveTxt');
        if(t && !window.__LIVE) t.textContent='示意数据 · 云端数据源未连上'; });
  }"""
new="""  const FALLBACK='https://raw.githubusercontent.com/leotao1970/kanpan-tw/main/data.json';
  function get(u){
    return fetch(u+(u.indexOf('?')>-1?'&':'?')+'_='+Date.now(),{cache:'no-store'})
      .then(r=>{ if(!r.ok) throw 0; return r.json(); });
  }
  function pull(){
    get('data.json').catch(()=>get(FALLBACK))
      .then(d=>{ try{ paint(d); }catch(e){ console.warn('paint',e); } })
      .catch(()=>{ const t=document.getElementById('liveTxt');
        if(t && !window.__LIVE) t.textContent='示意数据 · 云端数据源未连上'; });
  }"""
if old in s:
    s=s.replace(old,new,1)
if 'v2.1 实时</title>' in s:
    s=s.replace('v2.1 实时</title>','v2.2 实时</title>',1)
io.open(P,'w',encoding='utf-8').write(s)
print('changed' if s!=orig else 'no-change')
