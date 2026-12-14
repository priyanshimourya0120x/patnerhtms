(() => {
  const header=document.querySelector('.site-header'), menu=document.querySelector('.menu-toggle'), nav=document.querySelector('.nav-links');
  if(menu&&nav) menu.addEventListener('click',()=>{nav.classList.toggle('open');menu.textContent=nav.classList.contains('open')?'✕':'☰';});
  document.querySelectorAll('.nav-dropdown-toggle').forEach(link=>link.addEventListener('click',e=>{
    if(window.matchMedia('(max-width:760px)').matches){e.preventDefault();link.parentElement.classList.toggle('open');}
  }));
  window.addEventListener('scroll',()=>header?.classList.toggle('scrolled',window.scrollY>12),{passive:true});
  const observer=new IntersectionObserver(entries=>entries.forEach(entry=>{if(entry.isIntersecting){entry.target.classList.add('visible');observer.unobserve(entry.target);}}),{threshold:.12});
  document.querySelectorAll('.reveal').forEach(el=>observer.observe(el));
  // Audio is strictly opt-in. Short synthesized UI ticks; no autoplay or external audio file.
  let soundOn=false,audioContext;
  function tick(){if(!soundOn)return;try{audioContext||=new(window.AudioContext||window.webkitAudioContext)();const osc=audioContext.createOscillator(),gain=audioContext.createGain();osc.type='sine';osc.frequency.setValueAtTime(720,audioContext.currentTime);osc.frequency.exponentialRampToValueAtTime(520,audioContext.currentTime+.07);gain.gain.setValueAtTime(.018,audioContext.currentTime);gain.gain.exponentialRampToValueAtTime(.0001,audioContext.currentTime+.09);osc.connect(gain);gain.connect(audioContext.destination);osc.start();osc.stop(audioContext.currentTime+.09);}catch(e){}}
  document.querySelectorAll('.sound-toggle').forEach(btn=>btn.addEventListener('click',()=>{soundOn=!soundOn;btn.textContent=soundOn?'♪ Sound on':'♪ Sound off';btn.setAttribute('aria-pressed',String(soundOn));if(soundOn)tick();}));
  document.querySelectorAll('.btn,.module-tile,.module-full,.nav-links a,.story-card').forEach(el=>el.addEventListener('click',tick));
  const form=document.getElementById('demoForm');
  form?.addEventListener('submit',async e=>{e.preventDefault();const msg=document.getElementById('formMessage'),button=form.querySelector('button[type=submit]');const old=button.innerHTML;button.disabled=true;button.textContent='Sending…';try{const response=await fetch('/api/demo',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(Object.fromEntries(new FormData(form)))});const data=await response.json();msg.textContent=data.message;msg.style.color=data.ok?'#087f78':'#b44b3b';if(data.ok)form.reset();}catch(err){msg.textContent='Unable to reach the server. Please try again.';msg.style.color='#b44b3b';}finally{button.disabled=false;button.innerHTML=old;}});
  const password=document.getElementById('password'),toggle=document.getElementById('togglePassword');
  toggle?.addEventListener('click',()=>{password.type=password.type==='password'?'text':'password';toggle.textContent=password.type==='password'?'◉':'◎';});

  // Public read-only trial: credentials belong to a dedicated demo account, never an admin account.
  const tryDemo=document.getElementById('tryDemo');
  tryDemo?.addEventListener('click',()=>{
    const username=document.querySelector('input[name="username"]');
    const password=document.getElementById('password');
    const note=document.getElementById('trialNote');
    if(username) username.value='demo@panthertms.local';
    if(password) password.value='PantherDemo2026!';
    if(note) note.textContent='Demo credentials filled. This account is restricted to read-only access.';
    tryDemo.textContent='Demo credentials filled ✓';
  });
  // The supplied reference reel is capped to a short in-card preview.
  document.querySelectorAll('video[data-stop-at]').forEach(video=>{
    const stopAt=Number(video.dataset.stopAt)||20;
    video.addEventListener('timeupdate',()=>{
      if(video.currentTime>=stopAt){video.pause();video.currentTime=0;}
    });
  });
  const guide=document.getElementById('pantherGuide'),pop=document.getElementById('guidePop'),close=document.getElementById('guideClose');
  guide?.addEventListener('click',()=>{pop.hidden=!pop.hidden;tick();});close?.addEventListener('click',()=>{pop.hidden=true;});
})();