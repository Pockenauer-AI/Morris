// Public aggregates and original puzzle positions. No labels or training tables.
import {de,tr} from './language.mjs';
import {samples} from './study.mjs';
import {parse,points} from './rules.mjs';

let selected='errors';
const num=n=>n.toLocaleString(de?'de-AT':'en-US');
const rows=[
  {id:'classic',won:151,drawn:34,lost:7,errors:175,bytes:11906},
  {id:'linear',won:170,drawn:17,lost:5,errors:116,bytes:14385},
  {id:'a12',won:171,drawn:19,lost:2,errors:89,bytes:15093},
  {id:'g12',won:171,drawn:20,lost:1,errors:67,bytes:15093}
];
const label=id=>({classic:tr('Classical','Klassisch'),linear:'Linear',a12:'A12',g12:'G12'})[id];
function plot(metric) {
  selected=metric;
  const graph=document.getElementById('plot');
  const spec={
    errors:[180,tr('Mistakes on 3,600 unseen boards','Fehler in 3.600 neuen Stellungen'),
      tr('Shorter is better. A mistake gives up a win or turns a draw into a loss.','Kürzer ist besser. Als Fehler zählt ein vergebener Gewinn oder ein Remis, das zum Verlust wird.')],
    won:[192,tr('Wins in 192 games','Siege in 192 Partien'),
      tr('Longer is better. The opponents played with smaller search budgets.','Länger ist besser. Die Gegner hatten weniger Suchknoten zur Verfügung.')],
    bytes:[16000,tr('Complete player in bytes','Gesamte KI in Byte'),
      tr('Each trial build includes the game rules, search, model if any, all six levels and the three-against-three solver.',
      'Die Testversionen enthalten die Regeln, Suche, gegebenenfalls das Modell, alle sechs Stufen und den Löser für drei gegen drei.')]
  }[metric];
  for(const button of document.querySelectorAll('#measures button'))
    button.setAttribute('aria-pressed',String(button.dataset.metric===metric));
  graph.innerHTML='<figcaption>'+spec[1]+'</figcaption>'+rows.map(r=>'<div><span>'+label(r.id)+'</span>'+
    '<meter aria-label="'+label(r.id)+'" value="'+r[metric]+'" max="'+spec[0]+'"></meter><b>'+
    num(r[metric])+'</b></div>').join('')+'<p>'+spec[2]+'</p>';
}
function study(index,title) {
  const {a,b}=parse(samples[index]);
  const pieces=points.map((pos,i)=>{
    const x=62+(pos.charCodeAt(0)-97)*96,y=62+(7-Number(pos[1]))*96;
    const mask=1<<i;
    if(!((a|b)&mask))return '';
    return '<circle cx="'+x+'" cy="'+y+'" r="36" stroke="#48301e" stroke-width="5" fill="'+
      (a&mask?'#fffaf0':'#12382f')+'"/>';
  }).join('');
  return '<button type="button" data-puzzle="'+index+'"><svg viewBox="0 0 700 700" aria-hidden="true">'+
    '<rect width="700" height="700" rx="38" fill="#edc58e"/><use href="#network" stroke="#794e2a" stroke-width="9" fill="none"/>'+
    pieces+'</svg><span>'+title+'</span><svg class="go" aria-hidden="true"><use href="#arrow"/></svg></button>';
}

export function research() {
  const total=Number(document.querySelector('meta[name=agent-size]')?.content||0);
  const table=rows.map(({id,won,drawn,lost})=>'<tr><th scope="row">'+label(id)+'</th>'+
    [won,drawn,lost].map(n=>'<td>'+n+'</td>').join('')+'</tr>').join('');
  document.getElementById('research').innerHTML=`
    <p class="eyebrow">${tr('Inside the engine','Hinter den Zügen')}</p>
    <h1>${tr('How strong is a small player?','Wie stark ist eine kleine KI?')}</h1>
    <p class="lead">${tr('Perfect play from the empty board leads to a draw. We set out to build a small opponent that can spot mistakes and make a draw hard to hold. You can still beat it.',
      'Bei perfektem Spiel endet Mühle remis. Unser Ziel war eine kleine KI, die Fehler erkennt und es dir schwer macht, ein Remis zu halten. Du kannst sie trotzdem schlagen.')}</p>
    <section class="facts">
      <div><b>698</b>${tr('bytes of weights','Byte Modellgewichte')}</div>
      <div><b>${num(total)}</b>${tr('bytes for Master','Byte für Meister')}</div>
      <div><b>${num(120000)}</b>${tr('nodes per turn at most','Knoten pro Zug maximal')}</div>
    </section>
    <p>${tr('Master uses a 579-parameter network called G12. It looks at 44 features such as open mills and blocked stones. The search tries promising turns first, tracks repetitions and looks for replies that might tempt an opponent into a mistake.',
      'Meister nutzt ein Netz mit 579 Parametern namens G12. Es bewertet 44 Merkmale wie offene Mühlen und blockierte Steine. Die KI prüft aussichtsreiche Züge zuerst, zählt Wiederholungen und sucht nach Antworten, die den Gegner zu Fehlern verleiten könnten.')}</p>
    <p>${tr('Your browser does all the work. On slower devices a time limit can shorten the search. Only a solved endgame gets an exact label.',
      'Dein Browser übernimmt die ganze Berechnung. Auf langsameren Geräten kann ein Zeitlimit die Suche verkürzen. Nur gelöste Endspiele sind als exakt gekennzeichnet.')}</p>

    <h2>${tr('What fits in the download?','Wie viel Spielstärke passt in den Download?')}</h2>
    <p>${tr('We compared four players with up to 120,000 nodes per move. The classical player is smallest. Adding a 168-byte linear model reduced errors. A12 and G12 are the same size, but G12 learned from more positions, including games between earlier players.',
      'Wir verglichen vier Spieler mit bis zu 120.000 Suchknoten pro Zug. Die klassische KI ist am kleinsten. Ein lineares Modell mit 168 Byte senkte die Fehlerzahl. A12 und G12 sind gleich groß. G12 lernte aus mehr Stellungen, auch aus Partien früherer Varianten.')}</p>
    <div id="measures" class="picks" role="group" aria-label="${tr('Compare players','Spieler vergleichen')}">
      <button data-metric="errors">${tr('Mistakes','Fehler')}</button>
      <button data-metric="won">${tr('Wins','Siege')}</button>
      <button data-metric="bytes">${tr('Size','Größe')}</button>
    </div>
    <figure class="bars" id="plot" aria-live="polite"></figure>
    <p>${tr('The test included 2,400 positions from games and 1,200 constructed setups. The exact reference ignores match draw rules. G12 missed 35 forced wins and gave away 32 draws. Most mistakes came during placement.',
      'Der Test umfasste 2.400 Stellungen aus Partien und 1.200 künstliche Stellungen. Die exakten Vergleichswerte gelten ohne Remisregeln. G12 verpasste 35 erzwungene Gewinne und verlor 32 theoretische Remisstellungen. Die meisten Fehler passierten beim Setzen.')}</p>

    <h2>${tr('How often did it win?','Wie oft gewann die KI?')}</h2>
    <p>${tr('From 32 new, theoretically drawn openings, each player faced three computer opponents once in each color. The opponents had 1,700 to 8,500 nodes. One sometimes made random moves. Wins count one point and draws half a point.',
      'Aus 32 neuen, theoretisch ausgeglichenen Eröffnungen spielte jede Variante mit beiden Farben gegen drei Computergegner. Sie hatten 1.700 bis 8.500 Suchknoten. Einer spielte gelegentlich zufällig. Ein Sieg zählt einen Punkt, ein Remis einen halben.')}</p>
    <table><caption>${tr('Results from 192 games per player','Ergebnisse aus je 192 Partien')}</caption>
      <thead><tr><th scope="col">${tr('Player','Variante')}</th><th scope="col">${tr('Wins','Siege')}</th><th scope="col">${tr('Draws','Remis')}</th><th scope="col">${tr('Losses','Niederlagen')}</th></tr></thead>
      <tbody>${table}</tbody>
    </table>
    <p>${tr('G12 scored 94.3% of the available points. Resampling openings gave a 95% interval of 91.9% to 96.4%. These results describe this group of opponents. Your chances will depend on how you play.',
      'G12 holte 94,3 % der möglichen Punkte. Wiederholte Stichproben der Eröffnungen ergaben ein 95%-Intervall von 91,9 % bis 96,4 %. Das Ergebnis gilt für diese Gegner. Deine persönlichen Chancen hängen von deinem Spiel ab.')}</p>
    <h2>${tr('What if both sides have the same search budget?','Was passiert bei gleichem Suchbudget?')}</h2>
    <p>${tr('We gave both players the same limit of 120,000 nodes per turn and played 32 more drawn openings from both sides. Master scored 61.5% overall. The result against A12 was too close to pick a clear winner.',
      'Beide Seiten durften bis zu 120.000 Knoten pro Zug durchsuchen. Wir spielten 32 weitere ausgeglichene Eröffnungen mit beiden Farben. Meister holte insgesamt 61,5 % der Punkte. Gegen A12 war der Unterschied zu klein für einen eindeutigen Sieger.')}</p>
    <table id="equal"><caption>${tr('Master’s results in 64 games per opponent','Ergebnisse von Meister in je 64 Partien')}</caption>
      <thead><tr><th scope="col">${tr('Opponent','Gegner')}</th><th scope="col">${tr('Wins','Siege')}</th><th scope="col">${tr('Draws','Remis')}</th><th scope="col">${tr('Losses','Niederlagen')}</th></tr></thead>
      <tbody><tr><th scope="row">${label('classic')}</th><td>27</td><td>36</td><td>1</td></tr>
        <tr><th scope="row">Linear</th><td>22</td><td>36</td><td>6</td></tr>
        <tr><th scope="row">A12</th><td>12</td><td>42</td><td>10</td></tr></tbody>
    </table>
    <p>${tr('Against an opponent that always preserved the theoretical result and put pressure on draws, G12 drew 12 times and lost 4 times in 16 games. This much smaller test shows why a high score is no proof of perfect play.',
      'Gegen einen Gegner, der das theoretische Ergebnis stets hielt und bei Remis auf Druck spielte, erreichte G12 in 16 Partien 12 Remis und verlor 4 Partien. Diese kleinere Stichprobe zeigt, warum auch ein hoher Punktestand kein perfektes Spiel beweist.')}</p>
    <h2>${tr('Endgames with a proof','Endspiele mit Beweis')}</h2>
    <p>${tr('When both players have three or four stones left and no reserves, a move stays in this group or ends the game. That makes it possible to work backwards from every win and blockade. One independent check examined all ',
      'Haben beide Seiten nur noch drei oder vier Steine und keinen Vorrat mehr, bleibt jeder Zug in dieser Gruppe oder beendet die Partie. So lässt sich von allen Gewinnen und Blockaden aus rückwärts rechnen. Ein unabhängiges Prüfprogramm untersuchte alle ')}${num(79955761)}${tr(' legal turns in ',' legalen Züge in ')}${num(4916019)}${tr(' symmetry classes. It checked that winning moves make progress even against perfect defense and that a draw always leaves a safe move.',
      ' Symmetrieklassen. Es prüfte, dass Gewinnzüge selbst gegen beste Verteidigung vorankommen und in jeder Remisstellung ein sicherer Zug möglich ist.')}</p>
    <p>${tr('Master rebuilds that solution on demand, without downloading a table. This extra check left the recorded tournament moves unchanged. The proof excludes the quiet clock and repetitions. In a match these can end the game earlier, so the player sometimes falls back to search.',
      'Meister berechnet diese Lösung bei Bedarf selbst, ohne eine Tabelle herunterzuladen. Die zusätzliche Prüfung änderte keinen der aufgezeichneten Turnierzüge. Der Beweis gilt ohne Zuglimit und Wiederholungen. In einer Partie kann dadurch früher ein Remis entstehen. Dann greift die KI teils auf die normale Suche zurück.')}</p>
    <p>${tr('The extra 3,933 bytes matter in rare positions. In all 304 distinct three-against-four puzzles where winning takes 33 turns, search alone missed 231 wins. The endgame check recovered all 231. Try the last puzzle below to see one of them.',
      'In seltenen Stellungen machen die zusätzlichen 3.933 Byte den Unterschied. Bei drei gegen vier gibt es 304 Grundstellungen, in denen der Gewinn 33 Züge dauert. Die Suche allein übersah 231 davon. Die Endspielprüfung fand alle 231 Gewinne. Das letzte Beispiel unten zeigt einen davon.')}</p>
    <h2>${tr('Try an endgame','Probiere ein Endspiel')}</h2>
    <p>${tr('White moves first. Open a position and start it to play both sides. Use Hint to see the best move. The turn count includes both players.',
      'Weiß beginnt. Öffne eine Stellung und wähle „Losspielen“, um beide Seiten zu spielen. „Tipp“ zeigt einen optimalen Zug. Die Zugzahl umfasst beide Farben.')}</p>
    <div class="puzzles">
      ${study(1,tr('Hold the draw','Remis halten'))}
      ${study(3,tr('Win in 9 turns','Sieg in 9 Zügen'))}
      ${study(0,tr('Win in 25 turns','Sieg in 25 Zügen'))}
      ${study(2,tr('Win in 33 turns','Sieg in 33 Zügen'))}
    </div>
    <h2>${tr('Reading and sources','Quellen und Literatur')}</h2>
    <ul><li>Ralph Gasser, <a href="https://library.slmath.org/books/Book29/files/gasser.pdf">Solving Nine Men’s Morris</a>.</li>
    <li>Gábor E. Gévay &amp; Gábor Danner, <a href="https://arxiv.org/abs/1408.0032">Calculating Ultra-Strong and Extended Solutions for Nine Men’s Morris</a>.</li>
    <li><a href="https://huggingface.co/datasets/egwy7/nine-mens-morris-tables">${tr('egwy7’s exact tables','Exakte Tabellen von egwy7')}</a> · <a href="./egwy7.txt">${tr('MIT notice','MIT-Lizenz')}</a></li></ul>
    <a class="primary inline" href="#play">${tr('Try the player','Zum Spiel')} <svg aria-hidden="true"><use href="#arrow"/></svg></a>
  `;
  for(const button of document.querySelectorAll('#measures button'))button.onclick=()=>plot(button.dataset.metric);
  plot(selected);
}
