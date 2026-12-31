// Static labels are captured once before the game takes ownership of its live region.
// The selected language travels in the URL. No cookies or local storage.
const dictionary={
  'Morris AI on GitHub (opens in a new tab)':'Morris AI auf GitHub (öffnet in einem neuen Tab)',
  'Nine Men’s Morris':'Mühle','Play':'Spielen','How to play':'Anleitung','Research':'Forschung',
  'Main':'Hauptmenü','Game':'Spiel','Players':'Spieler','Sound effects':'Klangeffekte',
  'Board settings':'Bretteinstellungen','Board with 24 intersections':'Spielbrett mit 24 Punkten',
  'Undo':'Zurück','Hint':'Tipp','Restart':'Neustart','New game':'Neues Spiel',
  'Move history':'Zugliste','Review game':'Nachspielen','Save replay':'Partie speichern','Export':'Speichern',
  'Previous turn':'Voriger Zug','← Prev':'← Zurück','Next →':'Weiter →',
  'Play from here':'Hier weiterspielen','Exit review':'Zur Partie','Set up a board':'Stellung aufbauen',
  'Stones on the board':'Steine auf dem Brett','White':'Weiß','Black':'Schwarz','Erase':'Entfernen',
  'Clear':'Leeren','Win in 25':'Sieg in 25 Zügen','Hold a draw':'Remis halten','Next turn':'Nächster Zug','To move':'Am Zug',
  'Start after placement with 3 to 9 stones per side. The draw clock starts at zero. A setup may be unreachable in a normal game.':
    'Die Setzphase ist vorbei. Jede Seite hat 3 bis 9 Steine. Der Remiszähler startet bei null. Manche Stellungen lassen sich im normalen Spiel nicht erreichen.',
  'Cancel':'Abbrechen','Start position':'Losspielen','Open replay':'Partie öffnen',
  'Built for local play':'Spiel läuft auf deinem Gerät','Credits & privacy':'Impressum & Datenschutz',
  'Close':'Schließen','Game mode':'Spielmodus','Play computer':'Gegen KI','Two players':'Zu zweit','Watch AI':'KI gegen KI',
  'Play as':'Deine Farbe','Computer strength':'Spielstärke','Beginner':'Einstieg','Easy':'Leicht',
  'Normal':'Normal','Club':'Verein','Expert':'Experte','Master':'Meister','Start game':'Spiel starten',
  'Black strength':'Spielstärke Schwarz','Same as White':'Wie Weiß',
  'Move speed':'Zugtempo','Step':'Einzelzug',
  'Win in 33':'Sieg in 33 Zügen','Win in 9':'Sieg in 9 Zügen',
  'Win in 3':'Sieg in 3 Zügen','Win in 57':'Sieg in 57 Zügen',
  'Language':'Sprache','Show coordinates':'Koordinaten anzeigen','Show legal points':'Mögliche Züge zeigen',
  'Show last move':'Letzten Zug zeigen','High contrast':'Hoher Kontrast',
  'Restart this game?':'Partie neu starten?',
  'Return to the starting position and clear the move history. Your players and difficulty will stay the same.':
    'Die Partie beginnt wieder in der Ausgangsstellung. Die Zugliste wird gelöscht. Spieler und Spielstärke bleiben gleich.'
};
const choice=new URLSearchParams(location.search).get('lang');
export let de=choice==='de'||(choice!=='en'&&navigator.language.toLowerCase().startsWith('de'));
export const tr=(en,ger)=>de?ger:en;
export const word=en=>tr(en,dictionary[en]??en);
const bindings=[];
for(const select of document.querySelectorAll('select.pace')) {
  for(const ms of [750,1500,2500,4000,6000]) {
    const option=new Option('',String(ms),ms===2500,ms===2500);
    select.add(option);
    bindings.push(()=>{option.textContent=(ms/1000).toLocaleString(de?'de-AT':'en')+tr(' s per move',' s pro Zug');});
  }
}
const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
while(walker.nextNode()) {
  const node=walker.currentNode,text=node.data,key=text.trim();
  if(node.parentElement.closest('[data-locale]')||!Object.hasOwn(dictionary,key))continue;
  bindings.push(()=>{node.data=text.replace(key,word(key));});
}
for(const el of document.querySelectorAll('[aria-label],[title]'))for(const name of ['aria-label','title']){
  const original=el.getAttribute(name);
  if(original&&Object.hasOwn(dictionary,original))bindings.push(()=>el.setAttribute(name,word(original)));
}
const description=document.querySelector('meta[name=description]'),summary=description.content;
export function localize(german=de,update=false) {
  de=german;
  const code=de?'de':'en';
  document.documentElement.lang=code;
  description.content=tr(summary,'Spiele Mühle gegen eine kompakte KI oder zu zweit. Entdecke die Regeln und die Forschung hinter dem Computergegner.');
  for(const f of bindings)f();
  for(const box of document.querySelectorAll('[data-locale]'))box.hidden=box.dataset.locale!==code;
  const btn=document.getElementById('language');
  btn.textContent=tr('DE','EN');
  btn.title=tr('Deutsch','English');
  btn.setAttribute('aria-label',btn.title);
  document.getElementById('locale').value=code;
  if(update) {
    const url=new URL(location.href);
    url.searchParams.set('lang',code);
    window.history.replaceState(null,'',url);
  }
}
