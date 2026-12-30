// Public aggregates only. No trajectory, lookup record or local file reference.
import {de,tr} from './language.mjs';

export function research() {
  const num=n=>n.toLocaleString(de?'de-AT':'en-US');
  const tests=[
    [tr('Classical','Klassisch'),100],[tr('Linear','Linear'),84],
    [tr('Small network','Kleines Netz'),70],[tr('With extra data','Mehr Daten'),64]
  ];
  const chart=tests.map(([label,count])=>'<div><span>'+label+'</span>'+
    '<meter aria-label="'+label+'" min="0" max="120" value="'+count+'"></meter><b>'+count+'</b></div>').join('');
  const pairs=[
    [tr('Classical','Klassisch'),30,33,33],
    [tr('With endgame','Mit Endspiel'),33,32,31],
    [tr('Small network','Kleines Netz'),52,32,12],
    [tr('Combined','Kombiniert'),58,32,6]
  ];
  const table=pairs.map(row=>'<tr><th scope="row">'+row[0]+'</th>'+row.slice(1).map(n=>'<td>'+n+'</td>').join('')+'</tr>').join('');
  document.getElementById('research').innerHTML=`
    <p class="eyebrow">${tr('Inside the engine','Hinter den Zügen')}</p>
    <h1>${tr('How strong is a small player?','Wie stark ist eine kleine KI?')}</h1>
    <p class="lead">${tr(
      'With perfect play, Nine Men’s Morris ends in a draw. Our question is how much strength we can fit into a browser without downloading the full solution.',
      'Bei perfektem Spiel endet Mühle remis. Wie viel Spielstärke passt in einen Browser, ohne dass er die vollständige Lösung herunterladen muss?')}</p>
    <div id="findings">
      <h2>${tr('What happens on your device','So rechnet dein Gerät')}</h2>
      <p>${tr('The computer searches legal turns in a separate worker. It tries promising moves first, remembers useful work and keeps track of repetitions and the quiet clock. All 24 opening placements preserve a draw under the standard rules without clocks.',
      'Die KI prüft mögliche Züge in einem eigenen Browserprozess. Sie betrachtet aussichtsreiche Züge zuerst, merkt sich Zwischenergebnisse und zählt Wiederholungen und Züge ohne Schlag. Ohne Remisregeln halten alle 24 Eröffnungszüge das theoretische Remis.')}</p>
    </div>
    <h2>${tr('What does a better evaluation buy?','Was bringt eine bessere Bewertung?')}</h2>
    <p>${tr('We gave each player the same 1,800 search nodes per position. A mistake means losing a forced win or turning a draw into a loss. The reference gives exact results without a move clock. Shorter bars are better.',
      'Jede Variante durfte pro Stellung 1.800 Suchknoten prüfen. Als Fehler zählt ein vergebener Gewinn oder ein Remis, das zum Verlust wird. Die exakten Vergleichswerte gelten ohne Zuglimit. Kürzere Balken sind besser.')}</p>
    <figure class="bars"><figcaption>${tr('Mistakes on 1,800 development positions','Fehler in 1.800 Teststellungen aus der Entwicklung')}</figcaption>${chart}</figure>
    <p>${tr('These checks used 1,200 positions from games and 600 artificial setups. The linear model used 168 bytes. Both small networks used 1,358 bytes each. Extra training positions came from the neighborhoods of earlier mistakes.',
      '1.200 Stellungen stammen aus Partien, 600 wurden künstlich erzeugt. Das lineare Modell belegte 168 Byte, die beiden kleinen Netze je 1.358 Byte. Zusätzliche Trainingsstellungen entstanden im Umfeld früherer Fehler.')}</p>
    <div id="matches">
      <h2>${tr('Do the improvements win games?','Gewinnt die KI dadurch mehr Partien?')}</h2>
      <p>${tr('In a development tournament each player faced three computer opponents from 16 drawn openings, once in each color. The budget was 12,000 nodes per turn. The combined player used a 698-byte network, the endgame solver and a search that favors tactical pressure.',
        'Im Entwicklungsturnier spielte jede Variante mit beiden Farben gegen drei Computergegner aus 16 theoretisch ausgeglichenen Eröffnungen. Das Limit lag bei 12.000 Knoten pro Zug. Die kombinierte Variante nutzte ein 698 Byte großes Netz, den Endspiellöser und eine Suche, die taktischen Druck belohnt.')}</p>
      <table><caption>${tr('Results from 96 games per player','Ergebnisse aus je 96 Partien')}</caption>
        <thead><tr><th scope="col">${tr('Player','Variante')}</th><th scope="col">${tr('Wins','Siege')}</th><th scope="col">${tr('Draws','Remis')}</th><th scope="col">${tr('Losses','Niederlagen')}</th></tr></thead>
        <tbody>${table}</tbody>
      </table>
      <p>${tr('Computer opponents differ from people. Repeated openings also make results dependent. These scores cannot predict your chances of winning.',
        'Computergegner spielen anders als Menschen. Wiederholte Eröffnungen machen die Ergebnisse voneinander abhängig. Deine persönlichen Gewinnchancen lassen sich daraus nicht ableiten.')}</p>
    </div>
    <h2>${tr('How to make a draw harder to hold','Wie macht man ein Remis schwerer zu halten?')}</h2>
    <p>${tr('On 128 drawn boards we compared safe moves against seven fallible reply models. Neutral choices led to 176 mistakes in 896 trials within two opposing turns. Looking ahead for pressure raised that to 277. This separate experiment used exact tables. A mistake creates an opportunity that still has to be converted.',
      'Wir verglichen sichere Züge in 128 Remisstellungen mit sieben Modellen für fehlerhafte Antworten. Nach neutraler Auswahl passierten in den nächsten beiden Gegenzügen 176 Fehler in 896 Versuchen. Mit gezieltem Druck waren es 277. Für diesen separaten Versuch nutzten wir exakte Tabellen. Einen Vorteil muss man danach noch verwerten.')}</p>
    <h2>${tr('A small endgame with a proof','Ein kleines Endspiel mit Beweis')}</h2>
    <p>${tr('At three stones each and no reserves, every capture ends the game. Every other move stays inside the same set. An independent checker tested all ','Mit drei Steinen pro Seite und ohne Vorrat entscheidet jeder Schlag die Partie. Alle anderen Züge bleiben in dieser Gruppe. Ein unabhängiges Prüfprogramm kontrollierte alle ')}${num(9304570)}${tr(' legal turns across ',' legalen Züge in ')}${num(169626)}${tr(' symmetry classes. Winning lines must get closer to the end even against the toughest defense. A draw must always leave a safe reply.',' Symmetrieklassen. Gewinnwege müssen selbst gegen beste Verteidigung kürzer werden. Aus jeder Remisstellung muss ein sicherer Zug möglich bleiben.')}</p>
    <p>${tr('This proof covers that endgame without repetition or clock rules. It does not cover the whole game. A real match can end in a draw sooner. Try these positions on the board.',
      'Der Beweis gilt für dieses Endspiel ohne Wiederholungen oder Zuglimit. Er gilt nicht für das gesamte Spiel. Eine Partie kann durch die Remisregeln früher enden. Probiere diese Stellungen selbst aus.')}</p>
    <div class="examples"><button type="button" data-puzzle="0">${tr('Win in 25 turns','Sieg in 25 Zügen')} →</button><button type="button" data-puzzle="1">${tr('Hold the draw','Remis halten')} →</button></div>
    <h2>${tr('Reading and sources','Quellen und Literatur')}</h2>
    <ul><li>Ralph Gasser, <a href="https://library.slmath.org/books/Book29/files/gasser.pdf">Solving Nine Men’s Morris</a>.</li>
    <li>Gábor E. Gévay &amp; Gábor Danner, <a href="https://arxiv.org/abs/1408.0032">Calculating Ultra-Strong and Extended Solutions for Nine Men’s Morris</a>.</li>
    <li><a href="https://huggingface.co/datasets/egwy7/nine-mens-morris-tables">${tr('egwy7’s exact tables','Exakte Tabellen von egwy7')}</a> · <a href="./egwy7.txt">${tr('MIT notice','MIT-Lizenz')}</a></li></ul>
    <a class="primary inline" href="#play">${tr('Try the player','Zum Spiel')} <svg aria-hidden="true"><use href="#arrow"/></svg></a>
  `;
}
