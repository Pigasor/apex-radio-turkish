# Apex Radio — historique des versions / changelog

## 1.5.11-tr4
- 🇹🇷 Program Türkçe test edildi (103 sesli komut): Fransızca/İngilizce kalan cevaplar düzeltildi (« önü kaybediyorum » tavsiyeleri, farklar, saat, lastik sıcaklıkları, takım arkadaşı modu, pitwall).
- 🇹🇷 Hızlı komutlar ilk açılıştan Türkçe yükleniyor (önceden gereksiz yere Fransızca modeli indiriyordu).
- 🇹🇷 Anlık uyarılar (« önde daha yavaş araç », « duran araç », « sarı bayrak ») geç kaldıysa artık söylenmiyor, Fransızcadaki gibi.
- 🇹🇷 Çökme bildirimindeki saat « 20:52 » biçiminde.
- Günlük, çevirisi eksik cümleleri bir kez yazıyor (« [tr] sans traduction »).

## 1.5.11-tr3
- 🇹🇷 Stream Deck eklentisi (0.5.2) Türkçe: tuş yazıları (YAKIT, SIRA, PİT, SESSİZ…) ve tuş ayar pencereleri.

## 1.5.11-tr2
- 🇹🇷 Oyun içi kaplamalar (overlay) Türkçe: delta, göreli sıralama, yakıt, lastikler, harita, radar, eğitim.
- 🇹🇷 5 dakikalık eğitim artık Türkçe de açılıyor (Ayarlar → Yardım, ya da « eğitimi başlat »).
- 🇹🇷 38 yeni sesli komut Türkçe anlaşılıyor: « 40 litre koy », « depoda 60 litre », « 10 litre çıkar », « depoyu doldur », « %80 enerji koy », « oranı 0,96 yap », « yağmur lastiklerini tak », « slick tak », « önü kaybediyorum », « saat kaç », « trafik var mı », « brifing ver », « tasarruf ediyoruz », « yakıt yeter mi »…
- 🇹🇷 Türkçe hızlı komutlar (vosk): sık sorulan sorular anında anlaşılıyor, oyunda FPS düşüşü azalıyor. Model kurulumla gelir.
- 🇹🇷 Düğme ve ipucu metinleri Türkçe (ekran okuyucu dahil); çökme bildiriminde saat « 16:52 » biçiminde.
- 🇹🇷 Sesli komut çakışması: bir cümle başka bir komutun içinde kalıyorsa yalnızca uzun olan cevaplanır.

## 1.5.11-tr
- 🇹🇷 Apex Radio 1.5.11 tabanlı (1.5.4'ten 1.5.11'e kadar tüm yenilikler): oyun içi kaplamalar (overlay), iRacing, RaceRoom, ACC, rFactor 2 ve Assetto Corsa (2014) desteği, kupalar, rakiplerin stratejisi, « pitten çıkınca nerede olurum? », pilot hafızası, OBS klipleri, frenaj noktası bip sesi, Discord durumu, renk körlüğü renkleri.
- 🇹🇷 Yeni metinler Türkçeye çevrildi; yeni sesli komutlar Türkçe kalıplarla.
- 🇹🇷 Spotter ve bayrak cümleleri artık Türkçe de önceden hazırlanıyor ve hemen çalıyor (Ceren / Kaan çevrimiçi sesleriyle de).

## 1.5.3-tr2
- 🇹🇷 Ana projeden: AC EVO'da mavi bayrak (telsiz ve Stream Deck Apex ekranı); son turda (süre 0'da) artık yakıt tavsiyesi verilmiyor.

## 1.5.3-tr
- 🇹🇷 Türkçe sürüm (version turque).
- 🇹🇷 Apex Radio 1.5.3 tabanlı: Assetto Corsa EVO ve Automobilista 2 desteği, stint planlayıcısı (takım dayanıklılık yarışları), tur karşılaştırma sayfası, viraj viraj sürüş koçu, takım arkadaşı modu, son hız sorusu ve diğer yenilikler Türkçe.
- 🇹🇷 Türkçe çeviri dosyası `traductions/tr.json` (1574 metnin 1496'sı; kalanlar kod parçası), 61 sesli komutun hepsi Türkçe; ekleri yakalamak için kalıplarda « yakıt* » gibi kök yazımı.
- 🇹🇷 Ceren (kadın) ve Kaan: Microsoft'un çevrimiçi Türkçe sesleri; internet yoksa ya da servis 5 saniyede cevap vermezse çevrimdışı Kaan. Spotter cümleleri önceden hazırlanır; spotter konuşmayı keserse mesaj sonra yeniden söylenir.
- 🇹🇷 Türkçe ses ve ses tanıma modeli kurulum dosyasına dahil (ilk açılışta indirme yok); Windows Türkçe ise uygulama Türkçe açılır.
- 🇹🇷 Ana projeye de yarayacak düzeltmeler: ayarlardaki açılır listeler dil yüklenince çevriliyor, karşılaştırma sayfası artık diğer dilleri de gösteriyor, « une place », oturum adları ve ay adları diğer dillerde de çevriliyor.
## 1.5.11
- 🇫🇷 **iRacing, « répare tout »** : Apex demande la réparation rapide s'il t'en reste ; sinon il te dit de rester arrêté jusqu'au bout des réparations (avec le temps). Avant, il disait « on répare tout » sans rien faire.
- 🇬🇧 **iRacing, "repair everything"**: Apex requests a fast repair if you have one left; otherwise it tells you to stay stopped until repairs are done. Before, it said "full repairs" and did nothing.
- 🇫🇷 **AC EVO, voitures aux stands** : le spotter n'annonce plus les voitures garées ou à l'arrêt (ni rien quand tu es aux stands), et les voitures dans la voie des stands ou les garages ne sont plus annoncées comme « voiture arrêtée ».
- 🇬🇧 **AC EVO, cars in the pits**: the spotter no longer calls parked or stopped cars (nor anything while you're in the pits), and cars in the pit lane or garages are no longer called "stopped cars".
- 🇫🇷 **Trafic plus calme** : plus d'annonces de voitures derrière après le damier, et « Les 2 Hypercar sont là » une seule fois par voiture.
- 🇬🇧 **Calmer traffic calls**: no more cars-behind calls after the flag, and "The 2 Hypercars are here" once per car.
- 🇫🇷 **Écarts en essais et qualif** : l'ingé compare les meilleurs tours (« Chapman est 1,2 seconde plus rapide ») au lieu d'écarts sans sens (« 1108 secondes devant »).
- 🇬🇧 **Gaps in practice and quali**: the engineer compares best laps instead of meaningless gaps.
- 🇫🇷 **« Répète la température des pneus »** redonne les températures, « répète » ne répète plus « Pas compris », et « température pénale / peneuse » est compris.
- 🇬🇧 **"Repeat the tyre temperatures"** gives them again, and "repeat" no longer repeats "Didn't get that".
- 🇫🇷 **Noter un pilote** : Apex vise le pilote qui était près de toi pendant les 15 dernières secondes, on peut dire son nom (« note Dupont dangereux »), et « pas lui » corrige.
- 🇬🇧 **Marking a driver**: Apex aims at who was near you over the last 15 seconds, you can say his name, and "not him" corrects it.
- 🇫🇷 **Setup à la radio en fin de course** : le réglage et pourquoi, sans les valeurs illisibles à l'oreille ; elles restent dans l'atelier.
- 🇬🇧 **End-of-race setup on the radio**: the setting and why, without values that make no sense out loud.

## 1.5.10
- 🇫🇷 **Spotter** : de nouveau coupé en qualif (voitures fantômes sur LMU), et en pause 3 minutes si une voiture passe à travers la tienne (fantômes en essais en ligne).
- 🇬🇧 **Spotter**: off again in qualifying (ghost cars in LMU), and paused for 3 minutes when a car drives through yours (ghosts in online practice).
- 🇫🇷 **Voix et mises à jour qui ne se téléchargeaient pas** (« certificat expiré » alors que l'heure du PC est juste) : Apex réessaie avec sa propre liste de certificats.
- 🇬🇧 **Voices and updates that wouldn't download** ("certificate has expired" with the PC clock right): Apex retries with its own certificate list.
- 🇫🇷 **Moins de pertes de FPS** : « température des pneus » (et « température de mes pneus », « températures pneus »…) passe par la reconnaissance rapide même quand un petit mot est moins bien entendu.
- 🇬🇧 **Fewer FPS drops**: "tyre temperatures" goes through the quick recognition even when a small word is heard less clearly.
- 🇫🇷 « Je perds du arrière » compris comme « je perds l'arrière ».
- 🇬🇧 "Je perds du arrière" (French) understood as "losing the rear".

## 1.5.9
- 🇫🇷 **Spotter** : « C'est libre ! » dit plus tôt.
- 🇬🇧 **Spotter**: "Clear" called sooner.
- 🇫🇷 **Voitures plus lentes devant** : en plus de l'annonce 30 s avant, un court « Attention, GT3 plus lente devant » quand tu arrives dessus.
- 🇬🇧 **Slower cars ahead**: on top of the call 30 s before, a short "Careful, slower GT3 ahead" when you're about to catch it.
- 🇫🇷 **« Quelle heure est-il ? »** : l'ingé te donne l'heure, en un instant.
- 🇬🇧 **"What time is it?"**: the engineer tells you the time, instantly.
- 🇫🇷 **Voitures plus lentes devant** : annoncées plus souvent (au plus une toutes les 2 minutes, au lieu de 4).
- 🇬🇧 **Slower cars ahead**: called more often (at most one every 2 minutes, instead of 4).
- 🇫🇷 **Questions comprises plus vite quand le jeu charge le processeur** : si la compréhension traîne, Apex lui redonne la priorité normale après 4 secondes (un joueur attendait jusqu'à 2 minutes).
- 🇬🇧 **Questions understood faster when the game loads the CPU**: if understanding drags on, Apex gives it normal priority back after 4 seconds (a player waited up to 2 minutes).
- 🇫🇷 **Essais et qualif** : plus de comparaison au record pour un tour hors norme (« 7 minutes, à 338 secondes du record » après un passage au garage ou une sortie).
- 🇬🇧 **Practice and qualifying**: no more comparison to your best for an odd lap ("7 minutes, 338 seconds off your best" after a garage visit or an off).
- 🇫🇷 **Moins de pertes de FPS** : « température des pneus » et « mon meilleur tour / chrono » sont comprises par la reconnaissance rapide (en un instant), plus par la grande, qui prend plusieurs cœurs du processeur.
- 🇬🇧 **Fewer FPS drops**: "tyre temperatures" and "my best lap" are understood by the quick recogniser (instantly), no longer by the big one, which takes several CPU cores.
- 🇫🇷 **Spotter et drapeaux sans retard** : les annonces prêtes à l'avance (« à gauche », drapeau jaune, drapeau bleu) partent tout de suite, au lieu d'attendre que la voix finisse de préparer une autre phrase. Le silence au début de ces annonces (environ un quart de seconde) est retiré.
- 🇬🇧 **Spotter and flags without delay**: calls prepared in advance ("car left", yellow flag, blue flag) go out at once, instead of waiting for the voice to finish preparing another sentence. The silence at the start of these calls (about a quarter of a second) is removed.
- 🇫🇷 **Essais et qualif** : Apex annonce maintenant aussi les voitures plus rapides qui arrivent derrière, le trafic devant, le spotter et les voitures arrêtées devant (avant : en course seulement, alors qu'en multiclasse tout le monde roule ensemble).
- 🇬🇧 **Practice and qualifying**: Apex now also calls faster cars coming up behind, traffic ahead, the spotter and cars stopped ahead (before: race only, though in multiclass everyone is on track together).
- 🇫🇷 **Essence à la voix, en total** : « 60 litres dans le réservoir », « remplis jusqu'à 60 litres » règle le total voulu à la sortie de l'arrêt, sans calcul à faire. « Retire 10 litres » enlève 10 litres à ce qui était prévu.
- 🇬🇧 **Fuel by voice, as a total**: "60 litres in the tank", "fill up to 60 litres" sets the total you want leaving the stop, no maths needed. "Remove 10 litres" takes 10 litres off what was planned.
- 🇫🇷 **Nouvelle voix d'homme en italien** : Nicola (Kokoro), en plus de Paola.
- 🇬🇧 **New male voice in Italian**: Nicola (Kokoro), alongside Paola.
- 🇫🇷 **iRacing** : les sorties de piste (1x) et pertes de contrôle (2x) sont annoncées avec ton total d'incidents, et combien il en reste avant la pénalité s'il y a une limite. Drapeau noir à rond orange annoncé. iRating : « quel iRating ? », et dans « qui est devant / derrière ». Aux stands, Apex garde les pneus si tu ne demandes rien (iRacing ne donne l'usure qu'au stand et cochait les 4 pneus tout seul) : dis « change les pneus ».
- 🇬🇧 **iRacing**: off-tracks (1x) and loss of control (2x) are called with your incident total, and how many are left before the penalty if there's a limit. Meatball flag called. iRating: "what's the iRating?", and in "who's ahead / behind". In the pits, Apex keeps the tyres unless you ask (iRacing only gives wear in the pits and ticked all 4 tyres by itself): say "change the tyres".
- 🇫🇷 **Moins de chutes d'images/s quand l'ingé parle** (voix Estelle, Paul et le pack) : la voix se calcule sur un seul cœur, étalé sur la phrase, et en priorité la plus basse de Windows, le jeu passe avant.
- 🇬🇧 **Fewer FPS drops while the engineer talks** (Estelle, Paul and the voice pack): the voice is computed on a single core, spread over the sentence, at Windows' lowest priority, so the game comes first.
- 🇫🇷 **Setup fixe** : nouvelle case dans l'atelier setup (sous la durée de course). Cochée, l'ingé ne propose plus aucun changement de réglages (en piste, en fin de séance, à la voix), seulement des conseils de pilotage et d'aides en course.
- 🇬🇧 **Fixed setup**: new box in the setup workshop (under the race length). Ticked, the engineer no longer suggests setup changes (on track, after the session, by voice), only driving and in-car aid tips.
- 🇫🇷 **Atelier setup à la voix** : « enregistre le setup » (au garage, sur LMU) fait comme le bouton Créer : Apex met à jour son fichier APEX avec ses conseils, sans jamais toucher à ton setup. En piste, il attend que tu sois rentré.
- 🇬🇧 **Setup workshop by voice**: "save the setup" (in the garage, on LMU) works like the Create button: Apex updates its APEX file with its advice, never touching your setup. On track, it waits until you're in.
- 🇫🇷 **Voix** : si la voix choisie ne peut pas être téléchargée, Apex garde la voix actuelle et le dit (avant, il parlait avec une autre voix que celle choisie).
- 🇬🇧 **Voice**: if the chosen voice can't be downloaded, Apex keeps the current one and says so (before, it spoke with a different voice).
- 🇫🇷 **Places** : « Tu récupères une place, … est en difficulté » n'est plus dit deux fois de suite pour la même voiture.
- 🇬🇧 **Positions**: "You pick up a place, … is in trouble" is no longer said twice in a row for the same car.
- 🇫🇷 **Clips OBS** : chaque clip du jeu porte enfin le nom de son moment (avant, il prenait celui du moment d'avant : « Départ » sur le record perso…).
- 🇬🇧 **OBS clips**: each game clip now gets the name of its own moment (before, it took the previous one: "Start" on the personal best…).
- 🇫🇷 **Carte du circuit (AC EVO)** : plus de carte pleine de traits en étoile quand tu changes de configuration sur le même circuit (Brands Hatch Indy puis GP). Une carte incohérente n'est plus enregistrée, et une carte fausse déjà enregistrée est refaite.
- 🇬🇧 **Track map (AC EVO)**: no more map full of star-shaped lines when you switch layouts on the same track (Brands Hatch Indy then GP). An incoherent map is no longer saved, and a wrong saved map is rebuilt.
- 🇫🇷 **Places** : une grosse perte d'un coup (tête-à-queue, contact) est annoncée, au lieu d'un « une place de plus » qui sonnait faux juste après.
- 🇬🇧 **Positions**: a big loss at once (spin, contact) is now called, instead of a confusing "one place gained" right after.
- 🇫🇷 **AC EVO** : plus de « la piste se refroidit » quand tu quittes une course avant la fin.
- 🇬🇧 **AC EVO**: no more "the track is cooling down" when you leave a race before the end.
- 🇫🇷 **Tuto en anglais** : les étapes de l'arrêt aux stands se cochent aussi avec « set the pit menu », « pit stop » ou « change the wet tire » (le tuto restait bloqué).
- 🇬🇧 **Tutorial in English**: the pit stop steps now also tick with "set the pit menu", "pit stop" or "change the wet tire" (the tutorial got stuck).
- 🇫🇷 **AC EVO** : plus de « la piste se refroidit » après le drapeau à damier, en revenant au menu.
- 🇬🇧 **AC EVO**: no more "the track is cooling down" after the chequered flag, back in the menu.
- 🇫🇷 **Atelier setup AC EVO** : Apex ne propose plus de valeur au-delà des limites connues (ex. barre antiroulis arrière de la BMW M4 GT3 au minimum à 15 000) ; si une valeur n'a pas bougé au garage, un clic « pas pris » et Apex retient la limite pour cette voiture.
- 🇫🇷 **AC EVO, conseils setup à la radio** : plus de « barre antiroulis arrière plus souple » quand elle est déjà au minimum dans ton setup chargé.
- 🇬🇧 **AC EVO, setup advice on the radio**: no more "softer rear anti-roll bar" when it's already at its minimum in your loaded setup.
- 🇫🇷 **Voitures plus rapides derrière (multiclasse)** : annoncées plus tôt (7 s, 10 s pour un proto derrière une GT), avec le nombre (« 3 LMP2 arrivent derrière, 10 secondes »), puis une 2e fois quand elles sont dans tes roues (« Les 3 LMP2 sont là, garde ta ligne ») ; une annonce par catégorie toutes les 45 s au plus (avant : 3 minutes).
- 🇬🇧 **Faster cars behind (multiclass)**: called earlier (7 s, 10 s for a prototype behind a GT), with the count ("3 LMP2 cars coming up behind, 10 seconds"), then again when they're right behind ("The 3 LMP2 cars are here, hold your line"); one call per class every 45 s at most (before: 3 minutes).
- 🇫🇷 **iRacing (remarques d'un joueur)** : « Dernier tour ! » au drapeau blanc, « Attention, débris sur la piste ! » au drapeau débris, positions à jour pendant le tour (iRacing ne les change qu'à la ligne), et « change juste les pneus avant » marche enfin (aucune roue n'était demandée).
- 🇬🇧 **iRacing (player feedback)**: "Last lap!" on the white flag, "Careful, debris on track!" on the debris flag, positions updated during the lap (iRacing only updates them at the line), and "change just the front tyres" finally works (no wheel was requested).
- 🇫🇷 **« Garde les pneus »** ne touche plus qu'aux pneus dans le menu des stands : l'essence se règle à l'approche de l'arrêt, comme d'habitude (avant, elle était ajoutée tout de suite).
- 🇬🇧 **"Keep the tyres"** only changes the tyres in the pit menu: fuel is set as the stop approaches, as usual (before, it was added right away).
- 🇫🇷 **« Dernier tour ! »** annoncé en passant la ligne (course aux tours ou au temps).
- 🇬🇧 **"Last lap!"** called as you cross the line (lap or timed races).
- 🇫🇷 **Places** : plus de « 3 places de plus » pendant que les autres sont aux stands.
- 🇬🇧 **Positions**: no more "3 places gained" while the others are in the pits.
- 🇫🇷 **« Combien de temps va me coûter l'arrêt ? »** : Apex répond le temps perdu (appris sur les arrêts vus ici) et le temps à l'arrêt estimé par LMU, au lieu du tour d'arrêt.
- 🇬🇧 **"How much time will the stop cost?"**: Apex gives the time lost (learned from the stops seen here) and LMU's stationary time, instead of the stop lap.
- 🇫🇷 **Dégâts** : plus de « Contact, pas de dégâts » juste après « Roue perdue ! » ou une crevaison.
- 🇬🇧 **Damage**: no more "Contact, no damage" right after "Wheel lost!" or a puncture.
- 🇫🇷 **Mode équipier en ligne** : une voiture inconnue avec le nom générique « … Custom Team … » ne passe plus pour ton coéquipier.
- 🇬🇧 **Teammate mode online**: an unknown car with the generic "… Custom Team …" name is no longer taken for your teammate.
- 🇫🇷 **Stratégie (LMU)** : quand le jeu donne un réservoir plus petit que l'essence déjà dans la voiture, Apex annonçait un arrêt de trop (Peugeot 9X8 à Monza : « 2 arrêts », un seul a suffi) ; il ne le croit plus.
- 🇬🇧 **Strategy (LMU)**: when the game reports a tank smaller than the fuel already in the car, Apex called one stop too many (Peugeot 9X8 at Monza: "2 stops", one was enough); it no longer trusts it.
- 🇫🇷 **Au stand** : ce qui a été annoncé (« box box, énergie à 100 % ») est ce qui part au menu, plus 97 % recalculé à l'entrée des stands.
- 🇬🇧 **In the pits**: what was announced ("box box, energy to 100 %") is what goes to the menu, no more 97 % recalculated at pit entry.
- 🇫🇷 **Setup** : plus de conseil sur un réglage marqué N/A (« Aileron arrière de N/A à +1 cran ») ; un double clic sur Créer ne fait plus deux versions.
- 🇬🇧 **Setup**: no more advice on a setting shown as N/A ("Rear wing from N/A to +1 click"); a double click on Create no longer makes two versions.
- 🇫🇷 **« C'est full »** compris comme « fais le plein ».
- 🇬🇧 **"It's full"** understood as "fill it up".
- 🇫🇷 **Écart avec P2 en course multiclasse (LMU)** : quand le leader général prend un tour à une seule des deux voitures, Apex se trompait d'un tour (« P2 à 129,6 secondes », ou « il me faut un tour complet » toute la course).
- 🇬🇧 **Gap to P2 in multiclass races (LMU)**: when the overall leader laps only one of the two cars, Apex was off by a lap ("P2 129.6 seconds behind", or "I need a full lap" all race long).
- 🇫🇷 **« Règle le stand avec 5 % d'énergie »** avec déjà 50 % : Apex explique que le stand n'en remettrait pas, au lieu de « énergie à 5 % » puis « pas d'énergie » ; « rajoute 5 % d'énergie » ajoute 5 % à ce que tu as.
- 🇬🇧 **"Set the pit to 5 % energy"** with 50 % already: Apex explains the pit wouldn't add any, instead of "energy to 5 %" then "no energy"; "add 5 % energy" adds 5 % to what you have.
- 🇫🇷 **Questions mieux comprises** : « température de pistes » (c'était les pneus), « combien de temps de course », « où sont mes concurrents », « ma régularité ».
- 🇬🇧 **Better understood questions**: "track temperature" with a plural, "how much race time", "where are my rivals", "my consistency".
- 🇫🇷 **Briefing** : plus de « un arrêt prévu, vers le tour 28 » sur une course de 28 tours ; Apex dit que c'est juste pour aller au bout.
- 🇬🇧 **Briefing**: no more "one stop planned, around lap 28" in a 28-lap race; Apex says it's tight to go to the end.
- 🇫🇷 **Overlay radio (OBS et en jeu)** : il disparaît quand la radio se tait et revient à la phrase suivante.
- 🇬🇧 **Radio overlay (OBS and in game)**: it fades out when the radio is silent and comes back with the next message.
- 🇫🇷 **iRacing, spotter** : « libre » annoncé tout de suite (iRacing le dit déjà lui-même ; Apex attendait encore plus de 2 s).
- 🇬🇧 **iRacing, spotter**: "clear" called right away (iRacing already says it; Apex waited over 2 s more).
- 🇫🇷 **iRacing, contacts et dégâts** : Apex annonce les contacts (points d'incident) et les dégâts, avec le temps de réparation au stand (obligatoire ou facultatif) ; « comment est la voiture ? » en tient compte.
- 🇬🇧 **iRacing, contacts and damage**: Apex calls contacts (incident points) and damage, with the pit repair time (mandatory or optional); "how's the car?" takes it into account.
- 🇫🇷 **Commandes rapides** : si leur petit moteur de reconnaissance fait planter Apex (vu chez un joueur), Apex les coupe au lancement suivant, pour cette version ; la reconnaissance normale répond à tout.
- 🇬🇧 **Quick commands**: if their small recognition engine crashes Apex (seen on a player's PC), Apex turns them off at the next launch, for this version; normal recognition answers everything.
- 🇫🇷 **« Rajoute 10 litres »** avec un réservoir presque plein : Apex dit qu'il ne reste de la place que pour 3 litres (ou que c'est déjà plein), au lieu de « on remplit jusqu'à 33 litres » puis « 1 litres d'essence » (iRacing).
- 🇬🇧 **"Add 10 litres"** with an almost full tank: Apex says there's only room for 3 litres (or that it's already full), instead of "filling to 33 litres" then "1 litres of fuel" (iRacing).
- 🇫🇷 **AC EVO** : après le drapeau à damier, la course reste finie (plus de « les pneus ont du mal à monter » au tour de décélération).
- 🇬🇧 **AC EVO**: after the chequered flag, the race stays finished (no more "tyres are struggling to warm up" on the cool-down lap).
- 🇫🇷 **AC EVO** : plus de « Tour invalidé » sur la grille avant le départ ; une course relancée (« Recommencer ») est une vraie nouvelle course (départ, briefing, pneus froids).
- 🇬🇧 **AC EVO**: no more "Lap invalidated" on the grid before the start; a restarted race is a real new race (start, briefing, cold tyres).
- 🇫🇷 **Clips OBS + webcam à part** : si ta webcam a le filtre Source Record avec « Tampon de relecture » coché, Apex garde aussi son clip, en même temps que celui du jeu, renommé avec le moment (ex. « webcam - Dépassement P3 »).
- 🇬🇧 **OBS clips + separate webcam**: if your webcam has the Source Record filter with « Replay Buffer » ticked, Apex also keeps its clip, at the same time as the game clip, named after the moment.
- 🇬🇧 **AC EVO setup workshop**: no more values beyond known limits; if a value didn't change in the garage, click « not taken » and Apex remembers the limit for this car.
- 🇫🇷 **« Pas de réparation » corrigé** : la commande était prise pour une question sur le ratio d'essence (« répa-ratio-n ») et la réparation restait dans le menu des stands.
- 🇬🇧 **"No repair" fixed** (French): the command was taken for a fuel ratio question and the repair stayed in the pit menu.
- 🇫🇷 **Changement de plan annoncé** : quand l'économie d'essence ou d'énergie n'est pas tenue et qu'on repasse à un arrêt de plus, l'ingé le dit (et pourquoi il ne fait plus le plein à chaque arrêt).
- 🇬🇧 **Plan change announced**: when the fuel or energy saving isn't held and the plan goes back to one more stop, the engineer says so (and why he no longer fills up at each stop).
- 🇫🇷 **Défi de la semaine** 🏁 : chaque lundi, le site tire un circuit et une catégorie de Le Mans Ultimate. Roule-y avec Apex (compte relié, « Envoyer mes records perso » cochée) : ton meilleur tour valide sur le sec de la semaine compte tout seul. Classement sur le site (page Défi) et sur l'accueil d'Apex ; le lundi, podium annoncé sur Discord et rôle « Champion de la semaine » au gagnant. Nouveau trophée « Défi de la semaine » (participer, podium, victoire) : 21 trophées, 57 niveaux.
- 🇬🇧 **Weekly challenge** 🏁: every Monday, the website draws a track and a class of Le Mans Ultimate. Drive there with Apex (account linked, « Send my personal bests » ticked): your best valid dry lap of the week counts by itself. Standings on the website (Challenge page) and on Apex's home screen; on Monday, podium announced on Discord and « Champion of the week » role for the winner. New « Weekly challenge » trophy (take part, podium, win): 21 trophies, 57 levels.
- 🇫🇷 **Couleurs pour daltonien** (rouge-vert) : ⚙️ Réglages → Langue et apparence. Le vert devient bleu ciel et le rouge orange dans le tableau de bord, la vue téléphone, le pitwall et les overlays (delta, gaz/frein, pneus, usure, dégâts, compte-tours, essence).
- 🇬🇧 **Colour-blind colours** (red-green): ⚙️ Settings → Language & look. Green becomes sky blue and red becomes orange on the dashboard, phone view, pit wall and overlays (delta, throttle/brake, tyres, wear, damage, rev lights, fuel).
- 🇫🇷 **Overlays cachés au garage** : quand ta voiture est arrêtée dans son box (écran du garage de LMU, réglages, stratégie), les overlays ne s'affichent plus ; ils reviennent dès que tu sors du box.
- 🇬🇧 **Overlays hidden in the garage**: while your car sits in its garage box (LMU garage screen, setup, strategy), overlays no longer show; they come back as soon as you leave the box.
- 🇫🇷 **Overlay carte** : quand tu changes de circuit, la carte affiche maintenant le nouveau tracé (elle restait sur l'ancien).
- 🇬🇧 **Map overlay**: when you change track, the map now shows the new layout (it stayed on the old one).
- 🇫🇷 **Trophées** 🏆 : 21 trophées bronze, argent et or (57 niveaux) à gagner en roulant avec Apex : courses, victoires, podiums, heures, tours, circuits, voitures, records, courses propres, relais en équipe, arrêts aux stands, setups partagés, questions à l'ingé… Bouton « 🏆 TROPHÉES » en haut du tableau de bord. Tes courses passées comptent déjà ; les questions, courses propres, relais et partages se comptent à partir de cette version.
- 🇬🇧 **Trophies** 🏆: 21 bronze, silver and gold trophies (57 levels) to earn by driving with Apex: races, wins, podiums, hours, laps, tracks, cars, records, clean races, team stints, pit stops, shared setups, questions to the engineer… "🏆 TROPHIES" button at the top of the dashboard. Your past races already count; questions, clean races, stints and shares count from this version.
- 🇫🇷 **Rôles Discord automatiques** : ⚙️ Réglages → Site Apex Radio → « Envoyer mes trophées (site et rôles Discord) » (coupé par défaut), puis sur Discord : nom du serveur → Rôles liés. Rookie, Pilote, Pilote confirmé, Pro ou Légende selon ton nombre de trophées, plus Vainqueur (1 victoire) et Marathonien (100 h). Tes trophées s'affichent aussi sur le site (Mon compte, et à côté de ton pseudo au classement).
- 🇬🇧 **Automatic Discord roles**: ⚙️ Settings → Apex Radio website → "Send my trophies (website and Discord roles)" (off by default), then on Discord: server name → Linked Roles. Rookie, Pilote, Pilote confirmé, Pro or Légende depending on your number of trophies, plus Vainqueur (1 win) and Marathonien (100 h). Your trophies also show on the website (My account, and next to your name on the leaderboard).
- 🇫🇷 **Atelier setup sur AC EVO** 🔧 : choisis le setup chargé dans le jeu ; Apex lit ses réglages (pressions, carrossage, pincement, ressorts, butées, amortisseurs, barres antiroulis, freins, différentiel, direction, TC, ABS, hauteurs, aileron, essence), propose des changements après 3 tours propres (mêmes règles que sur LMU) et crée « APEX <circuit> Course » (ou Qualif) à côté, à charger au garage. Ton setup n'est jamais modifié. AC EVO ne donne pas les limites de chaque réglage : Apex fait de petits pas, vérifie les valeurs au garage. Les fichiers APEX comptent pour le trophée Atelier.
- 🇬🇧 **Setup workshop on AC EVO** 🔧: pick the setup loaded in the game; Apex reads its settings (pressures, camber, toe, springs, bump stops, dampers, anti-roll bars, brakes, differential, steering, TC, ABS, ride heights, wing, fuel), suggests changes after 3 clean laps (same rules as on LMU) and creates "APEX <track> Course" (or Qualif) next to it, to load in the garage. Your setup is never changed. AC EVO doesn't give each setting's limits: Apex takes small steps, check the values in the garage. APEX files count for the Workshop trophy.
- 🇫🇷 **Atelier setup, garde au sol** (LMU) : Apex propose maintenant la hauteur de caisse, essieu par essieu. Le fond touche à haute vitesse : 3e élément plus ferme sur les prototypes (ressort ou butée), sinon un cran plus haut ; il touche sur les bosses : un cran plus haut ; la voiture reste haute partout : à essayer, un cran plus bas aux deux essieux. Un élément débranché (3e ressort « Détaché ») n'est jamais branché par Apex.
- 🇬🇧 **Setup workshop, ride height** (LMU): Apex now suggests ride height, axle by axle. Floor hitting at high speed: stiffer third element on prototypes (spring or packer), otherwise one click higher; hitting over bumps: one click higher; the car stays high everywhere: worth a try, one click lower on both axles. A detached element (third spring "Detached") is never connected by Apex.
- 🇫🇷 **Assiette pour les virages rapides** (LMU et AC EVO) : après l'aileron, l'arrière un cran plus haut contre le sous-virage, l'avant un cran plus haut contre le survirage.
- 🇬🇧 **Rake for fast corners** (LMU and AC EVO): after the wing, the rear one click higher against understeer, the front one click higher against oversteer.
- 🇫🇷 **Partage des setups AC EVO** en un clic depuis l'atelier : sur Discord (forum des setups AC EVO) ou sur le site Apex Radio, qui accepte aussi les fichiers .carsetup.
- 🇬🇧 **Share AC EVO setups** in one click from the workshop: on Discord (AC EVO setups forum) or on the Apex Radio website, which also takes .carsetup files.
- 🇫🇷 **Pack de voix** 🎙️ : 15 voix de plus pour l'ingé en français (Alba, Anna, Azelma, Éponine, Eve, Fantine, Jane, Mary, Vera, Caro, George, Charles, Michael, Bill, Peter), avec le même moteur qu'Estelle et Paul : 3 Mo à télécharger pour chacune. Ce sont des voix anglaises qui parlent français, avec un léger accent. ⚙️ Réglages → Voix de l'ingénieur.
- 🇬🇧 **Voice pack** 🎙️: 15 more French engineer voices (Alba, Anna, Azelma, Éponine, Eve, Fantine, Jane, Mary, Vera, Caro, George, Charles, Michael, Bill, Peter), same engine as Estelle and Paul: a 3 MB download each. English speakers talking French, with a slight accent. ⚙️ Settings → Engineer's voice.
- 🇫🇷 **Fiches des ingés** 🧑‍🔧 : dans ⚙️ Réglages → Voix de l'ingénieur, chaque voix a sa fiche, la plupart avec un portrait ; un clic pour la choisir, et l'ingé se présente (idée d'un membre du Discord).
- 🇬🇧 **Engineer cards** 🧑‍🔧: in ⚙️ Settings → Engineer's voice, every voice has its card, most with a portrait; one click to pick it, and the engineer introduces themselves (idea from a Discord member).
- 🇫🇷 **Écran d'attente** 🏁 : la liste des 8 jeux pris en charge (il n'en citait que 4), aussi dans les premiers pas.
- 🇬🇧 **Waiting screen** 🏁: the list of the 8 supported games (it only named 4), also in the first steps.
- 🇫🇷 **Personnalités d'ingé** 🎭 : dans ⚙️ Réglages, « Personnalité de l'ingé » : Sobre, Pro (comme avant), Chaleureux ou Taquin. Elle change la façon de parler (places gagnées, départ, podium, damier, petite discussion), jamais la quantité : les chiffres, les alertes et le spotter restent les mêmes. L'ancien ton « Détendu » devient « Chaleureux ».
- 🇬🇧 **Engineer personalities** 🎭: in ⚙️ Settings, "Engineer's personality": Plain, Pro (as before), Warm or Cheeky. It changes how the engineer talks (places gained, start, podium, chequered flag, small talk), never how much: numbers, alerts and the spotter stay the same. The old "Laid-back" tone becomes "Warm".
- 🇫🇷 **Image des trophées** 📤 : sur la page Trophées, « Image à partager » fait une image de tes trophées (total, rôle, médailles) ; elle est copiée, il n'y a plus qu'à la coller dans Discord avec Ctrl+V.
- 🇬🇧 **Trophy image** 📤: on the Trophies page, "Image to share" makes an image of your trophies (total, role, medals); it's copied, just paste it in Discord with Ctrl+V.
- 🇫🇷 **Stratégie des rivaux** 🧠 (LMU et rFactor 2) : en course, demande « quand s'arrête la voiture devant ? » (ou derrière, ou « P5 », ou « la stratégie des rivaux ») : Apex compte leurs arrêts, estime quand ils vont rentrer d'après leurs relais, et te dit si ton arrêt prévu tient, si tu peux tenter l'undercut ou s'il vaut mieux rester dehors. Seulement quand tu le demandes : rien de plus à la radio (idée d'un membre du Discord).
- 🇬🇧 **Rivals' strategy** 🧠 (LMU and rFactor 2): in the race, ask "when will the car ahead pit?" (or behind, or "P5", or "the rivals' strategy"): Apex counts their stops, estimates when they'll pit from their stints, and tells you whether your planned stop holds, whether you can try the undercut or should stay out. Only when you ask: nothing more on the radio (idea from a Discord member).
- 🇫🇷 **Où je ressors ?** 🔄 (LMU, rFactor 2, AMS2, RaceRoom) : en course, demande « où je ressors si je rentre maintenant ? ». Apex dit combien coûte l'arrêt, ta place à la sortie, qui sera devant et derrière, et s'il y a du trafic. Le temps perdu au stand est appris sur les arrêts qu'il voit (les tiens et ceux des autres) et gardé pour la prochaine course sur ce circuit. Une question au conditionnel (« si je rentre… ») ne règle jamais le menu des stands.
- 🇬🇧 **Where do I rejoin?** 🔄 (LMU, rFactor 2, AMS2, RaceRoom): in the race, ask "where do I rejoin if I pit now?". Apex tells you what the stop costs, your place when you rejoin, who'll be ahead and behind, and whether there's traffic. The time lost in the pits is learnt from the stops it sees (yours and the others') and kept for the next race at that track. A question ("if I pit…") never sets the pit menu.
- 🇫🇷 **Les virages qui coûtent** 📉 : Apex chronomètre chaque virage sur tes tours propres. Le débrief montre les 3 virages où tu perds le plus par rapport à ton meilleur passage de la séance ; « où je perds du temps ? » te donne le pire en course ; et au briefing de la course suivante sur ce circuit, l'ingé te rappelle où tu perdais le plus la dernière fois.
- 🇬🇧 **Costly corners** 📉: Apex times every corner on your clean laps. The debrief shows the 3 corners where you lose the most compared to your best pass this session; "where am I losing time?" gives you the worst one on track; and at the briefing of your next race at that track, the engineer reminds you where you lost the most last time.
- 🇫🇷 **Statut Discord** 🎮 : ⚙️ Réglages → Statut Discord → « Afficher ma course sur mon profil Discord » (coupé par défaut). Tes amis voient « Apex Radio », le jeu, le circuit, la séance et ta place, avec un lien vers le site et vers le Discord.
- 🇬🇧 **Discord status** 🎮: ⚙️ Settings → Discord status → "Show my race on my Discord profile" (off by default). Your friends see "Apex Radio", the game, the track, the session and your place, with a link to the website and to the Discord.
- 🇫🇷 **Clips OBS** 🎬 : ⚙️ Réglages → Clips OBS (coupé par défaut). Aux moments forts (dépassement, accrochage, tête-à-queue, départ, arrivée, record, et « garde ce moment » dit à l'ingé), Apex demande à OBS de garder les dernières secondes (tampon de relecture) et nomme le fichier avec le moment. Si OBS enregistre, le moment et son minutage dans l'enregistrement sont notés dans Documents\Apex Radio\Clips. OBS 28 ou plus.
- 🇬🇧 **OBS clips** 🎬: ⚙️ Settings → OBS clips (off by default). At the big moments (overtake, contact, spin, start, finish, personal best, and "clip that" said to the engineer), Apex asks OBS to keep the last seconds (replay buffer) and names the file after the moment. If OBS is recording, the moment and its time in the recording are noted in Documents\Apex Radio\Clips. OBS 28 or later.
- 🇫🇷 **Bip au point de freinage** 🔔 (essais) : ⚙️ Réglages → « Bip à ton point de freinage » (coupé par défaut). En essais, un petit bip là où tu commençais à freiner sur ton meilleur tour, virage par virage, pour trouver tes repères. Jamais en qualif ni en course.
- 🇬🇧 **Braking point beep** 🔔 (practice): ⚙️ Settings → "Beep at your braking point" (off by default). In practice, a short beep where you started braking on your best lap, corner by corner, to find your marks. Never in qualifying or races.
- 🇫🇷 **Mémoire des pilotes** 👥 : en course, dis « note ce pilote dangereux » (ou « propre ») : celui qui vient de te toucher, sinon la voiture la plus proche, ou « le pilote devant » / « derrière ». Quand tu le recroises, dans cette course ou une autre, l'ingé te prévient (« attention, Dupont juste derrière : tu l'as noté dangereux »), au plus deux fois par course. Il le dit aussi quand tu demandes qui est devant ou derrière, et au briefing. La liste est dans ⚙️ Réglages → Pilotes notés (changer, oublier, ajouter à la main) ; un ⚠ les signale sur l'écran Pitwall. Rien n'est envoyé nulle part.
- 🇬🇧 **Driver memory** 👥: in the race, say "mark this driver as dangerous" (or "clean"): the one who just hit you, otherwise the closest car, or "the driver ahead" / "behind". When you meet him again, in this race or another, the engineer warns you ("careful, Dupont right behind: you marked him as dangerous"), at most twice a race. He also says it when you ask who's ahead or behind, and in the briefing. The list is in ⚙️ Settings → Marked drivers (change, forget, add by hand); a ⚠ flags them on the Pitwall screen. Nothing is sent anywhere.
- 🇫🇷 **Course de démo** 🎬 : un vrai plateau de 16 voitures (Hypercar et LMGT3) pour découvrir les nouveautés : les autres s'arrêtent vraiment au stand (stratégie des rivaux, « où je ressors ? »), des bagarres devant et derrière, un pilote noté propre et un noté dangereux, un virage qui coûte du temps. Ton arrêt au stand coûte enfin du temps, comme dans le jeu. La démo n'écrit rien dans tes pilotes notés.
- 🇬🇧 **Demo race** 🎬: a real field of 16 cars (Hypercar and LMGT3) to try the new features: the others really pit (rivals' strategy, "where do I rejoin?"), battles ahead and behind, one driver marked clean and one marked dangerous, a corner that costs time. Your pit stop finally costs time, like in the game. The demo writes nothing to your marked drivers.
- 🇫🇷 **Intonation plus naturelle** : avec Estelle, Paul et le pack, une petite respiration entre deux phrases et le ton qui monte sur « Victoire ! » ou « À gauche ! » ; avec toutes les voix, le spotter et les alertes courtes (« Box, box ! », « Limiteur ! ») un peu plus rapides, les infos et les réponses au débit normal.
- 🇬🇧 **More natural intonation**: with Estelle, Paul and the pack, a short breath between sentences and the tone rising on "Victoire !" or "À gauche !"; with every voice, the spotter and short alerts ("Box, box!", "Pit limiter!") a little faster, info and answers at normal pace.
- 🇫🇷 **Corrections** : dans l'atelier, « Choisir le dossier de LMU » ne s'affiche plus quand Apex a déjà trouvé le dossier ; sur Assetto Corsa (2014), les conseils de carrossage étaient inversés sur les roues gauches (intérieur et extérieur du pneu mélangés).
- 🇬🇧 **Fixes**: in the workshop, "Choose the LMU folder" no longer shows when Apex already found the folder; on Assetto Corsa (2014), camber advice was reversed on the left wheels (inner and outer tyre edges swapped).
- 🇫🇷 **Traductions** (merci Yoshitaka) : en italien, allemand, espagnol, néerlandais et portugais, des morceaux de phrases de l'ingé restaient en français : réglage changé en piste (« Contrôle de traction passé… »), entrée et sortie de virage, premier chrono de référence en qualif, « Toi » devant tes questions dans le débrief.
- 🇬🇧 **Translations** (thanks Yoshitaka): in Italian, German, Spanish, Dutch and Portuguese, parts of some engineer sentences stayed in French: setting changed on track ("Contrôle de traction passé…"), corner entry and exit, first reference lap in qualifying, "Toi" before your questions in the debrief.

## 1.5.8
- 🇫🇷 **Tuto en 5 minutes** : proposé au premier lancement, l'ingé te montre tout ce qu'il sait faire, au garage puis en course (à refaire dans ⚙️ Réglages → Aide). En français et en anglais.
- 🇬🇧 **5-minute tutorial**: offered at first launch, the engineer shows you everything he can do, in the garage then in a race (again from ⚙️ Settings → Help). In French and English.
- 🇫🇷 **Nouvelles voix françaises : Estelle et Paul** (Pocket TTS de Kyutai), à la place de Jessica et Pierre (retirées : leur licence n'était pas claire). Si tu avais Jessica ou Pierre, Apex passe tout seul à Estelle ou Paul (téléchargement unique d'environ 170 Mo). Phrases radio complètes pour être bien comprises, et le spotter parle avec la voix de l'ingé.
- 🇬🇧 **New French voices: Estelle and Paul** (Kyutai Pocket TTS), replacing Jessica and Pierre (removed: unclear licence). If you had Jessica or Pierre, Apex switches to Estelle or Paul by itself (one-time download, about 170 MB). Full-sentence radio calls so they're well understood, and the spotter uses the engineer's voice.
- 🇫🇷 **Site Apex Radio** (https://apex-radio.lolotuner.workers.dev) : classement des chronos et partage de setups, avec ton compte Discord. ⚙️ Réglages → Site Apex Radio pour relier Apex, envoyer tes records perso au classement (si tu coches la case) et partager un setup de l'atelier en un clic.
- 🇬🇧 **Apex Radio website**: lap time leaderboard and setup sharing, with your Discord account. ⚙️ Settings → Apex Radio website to link Apex, send your personal bests to the leaderboard (if you tick the box) and share a workshop setup in one click.
- 🇫🇷 **Météo au garage** : « quelle météo » répond dès le garage (temps, air, piste) avec les prévisions de la course sur LMU. **Conseil setup au garage** : après la course, « qu'est-ce que tu changerais au setup » répond avec l'analyse de tes tours.
- 🇬🇧 **Weather in the garage**: "what's the weather" answers from the garage (conditions, air, track), with the race forecast on LMU. **Setup advice in the garage**: after the race, "what would you change on the setup" answers from your laps.
- 🇫🇷 **Moins de chutes d'images/s quand tu parles** : 25 phrases courantes de plus comprises en un instant, et le jeu passe avant la reconnaissance vocale. Reconnaissance vocale en un seul mode, le rapide (le mode « précis » était 2 à 3 fois plus lent en course ; son modèle de 1,5 Go, dossier `models\whisper` de `%LOCALAPPDATA%\Apex Radio`, peut être supprimé).
- 🇬🇧 **Fewer FPS drops when you talk**: 25 more common phrases understood instantly, and the game comes before speech recognition. A single speech recognition mode, the fast one (the "precise" mode was 2–3× slower in races; its 1.5 GB model can be deleted).
- 🇫🇷 **Plantage corrigé** : Apex se fermait d'un coup quand on appuyait sur le bouton radio pendant que l'ingé parlait. Si Apex se ferme encore tout seul, le journal dit où, et un bandeau le dit au lancement suivant avec le journal à copier en un clic pour Discord (#bugs). Apex caché près de l'horloge ne retient plus l'arrêt du PC.
- 🇬🇧 **Crash fixed**: Apex could close suddenly when you pressed the radio button while the engineer was talking. If Apex ever closes by itself again, the log says where, and a banner says so at the next launch with the log to copy in one click for Discord (#bugs). Apex hidden in the tray no longer holds up PC shutdown.
- 🇫🇷 **Effet radio coupé par défaut** : les voix sont plus naturelles sans. Tu l'aimes ? Coche-le dans ⚙️ Réglages → Effet radio.
- 🇬🇧 **Radio effect off by default**: voices sound more natural without it. Like it? Tick it in ⚙️ Settings → Radio effect.
- 🇫🇷 **Overlay delta** : comparé au meilleur tour de la séance (comme la ligne MEILLEUR) ; au choix, à ton record (Réglages → Overlays). **Raccourci volant** pour cacher / montrer tous les overlays.
- 🇬🇧 **Delta overlay**: compared with the session best (like the BEST line); or with your record (Settings → Overlays). **Wheel shortcut** to hide / show all overlays.
- 🇫🇷 **Corrections** : « tout est chaud » seulement quand les pneus et les freins le sont vraiment ; plus de faux virages sur les cartes enregistrées bruitées ; « reparle » n'est plus compris « répare-le » ; atelier : « Envoyer à mon équipe » caché sans webhook, et un message clair quand aucun circuit n'est détecté.
- 🇬🇧 **Fixes**: "everything's warm" only when tyres and brakes really are; no more false corners on noisy recorded maps; "talk again" no longer mistaken for a repair order (French); workshop: "Send to my team" hidden without a webhook, and a clear message when no track is detected.

## 1.5.7
- 🇫🇷 **iRacing (bêta)** : spotter donné par le jeu (avec « deux à gauche / à droite »), neutralisations et voiture de sécurité, limite de vitesse des stands, arrêt réglé à la voix (essence, pneus), lancement d'iRacing. Pas encore essayé en jeu sur cette version.
- 🇬🇧 **iRacing (beta)**: game spotter (incl. "two left / right"), cautions and pace car, pit speed limit, pit stop set by voice (fuel, tyres), iRacing launcher.
- 🇫🇷 **AC EVO** : voitures garées aux stands plus annoncées « arrêtées » ; plus de « tour invalidé » sur la grille avant le départ ; « combien de tours » compris même mal entendu.
- 🇬🇧 **AC EVO**: cars parked in the pits no longer called "stopped"; no "lap invalidated" on the grid; "how many laps" understood even misheard.
- 🇫🇷 **Réglages plus lisibles** : menus déroulants et parties repliables bien visibles, micro à côté de la sortie du son, ancienne ligne « Overlay OBS » retirée (les adresses sont dans Overlays → Dans OBS).
- 🇬🇧 **Clearer settings**: visible drop-down menus and folding sections, mic next to the sound output, old "OBS overlay" row removed (addresses are in Overlays → In OBS).
- 🇫🇷 **Assetto Corsa (2014)** : nouveau jeu, proposé par **AtYpik** (`ac1.py`, application dans le jeu `ac1_app/ApexRadioAC1`, `Installer-app-AC1.bat`, voir README-AC1.md).
- 🇬🇧 **Assetto Corsa (2014)**: new game, contributed by **AtYpik** (in-game app for spotter and gaps, see README-AC1.md).
- 🇫🇷 **Relais en équipe** : relais de l'équipier comptés en mode équipier, plus de double compte au changement de pilote, recalage sur le pilote vu au volant.
- 🇬🇧 **Team stints**: teammate's stints counted, no double count at driver change, re-sync on the driver seen in the car.
- 🇫🇷 **Dégâts** : zones touchées et état en % à la radio, schéma au tableau de bord (aussi l'équipier) et autour des pneus dans l'overlay.
- 🇬🇧 **Damage**: hit zones and condition in % on the radio, diagram on the dashboard (teammate too) and around the tyres in the overlay.
- 🇫🇷 **Overlays** : temps restant et tour dans le Delta, relatif selon les temps de passage du tour de référence.
- 🇬🇧 **Overlays**: time left and lap in Delta, relative based on reference split times.
- 🇫🇷 **Plugin Stream Deck** livré avec Apex (Réglages → Installer) et joint à chaque version.
- 🇬🇧 **Stream Deck plugin** shipped with Apex (Settings → Install) and attached to every release.
- 🇫🇷 **Voix plus légère** (moins de chutes d'images/s), **questions pneus** (4 températures, 4 usures), **moins de bavardage** (catégorie plus rapide derrière, stands de l'équipier).
- 🇬🇧 **Lighter voice** (fewer FPS drops), **tyre questions** (4 temps, 4 wear values), **less chatter**.
- 🇫🇷 **Corrections** : plein au dernier arrêt quand un plein suffit, arrêts du débrief hors ligne et tours sans temps gardés, TC Cut / TC Slip repris par l'atelier setup, débrief tous les 10 tours, page Comparer traduite.
- 🇬🇧 **Fixes**: full tank at the last stop, offline debrief stops and untimed laps, TC Cut / Slip in the setup workshop, Compare page translated.

## 1.5.6
- 🇫🇷 **3 nouveaux jeux** : RaceRoom (`raceroom.py`), ACC (`acc.py`, classement par l'API broadcasting) et rFactor 2 (`rf2.py`, module de The Iron Wolf compilé dans l'installateur et installé tout seul).
- 🇬🇧 **3 new games**: RaceRoom, ACC (standings through the broadcasting API) and rFactor 2 (The Iron Wolf's plugin, built by the installer and set up automatically).
- 🇫🇷 **Spotter en bips** au choix, « libre » une seule fois et plus après un dépassement rapide. **Overlays** : nouveau look, bloc Inputs + tour de référence en pointillés, carte avec secteurs jaunes, radar AMS2 / AC EVO, adresses OBS.
- 🇬🇧 **Beep spotter** option, fewer "clear" calls. **Overlays**: new look, Inputs block with dotted reference lap, yellow sectors on the map, AMS2 / AC EVO radar, OBS addresses.
- 🇫🇷 **Débrief : section Pneus** (usure, températures, pressions, freins par tour et par relais). **Conseils de pilotage** dits juste avant le virage, plus variés. « Je perds l'avant / l'arrière ».
- 🇬🇧 **Debrief: Tyres section** (wear, temperatures, pressures, brakes per lap and stint). **Driving tips** just before the corner, more varied. "I'm losing the front / rear".
- 🇫🇷 **Relais** en 3 étapes, grille d'indisponibilités, heure UTC. **Atelier setup** : autre fichier, conseils mis de côté. **Volume** jusqu'à 0,1. Phrases mal entendues, crevaison une fois par roue, Comparer corrigé.
- 🇬🇧 **Stints** in 3 steps, availability grid, UTC time. **Setup workshop**: another file, parked tips. **Volume** down to 0.1. Misheard phrases, puncture once per wheel, Compare fixed.

## 1.5.5
- 🇫🇷 **Retour de force** : les boutons du volant sont lus en mode partagé (Raw Input) ; avant, SDL prenait le volant en accès exclusif et le jeu pouvait perdre le retour de force.
- 🇬🇧 **Force feedback**: wheel buttons are read in shared mode (Raw Input); SDL used to lock the wheel exclusively.
- 🇫🇷 **Fuel ratio** (Hypercars, GT3) calculé et réglé au stand, « quel est mon ratio ? », « mets le ratio à 0,96 et 100 % de VE ».
- 🇬🇧 **Fuel ratio** (Hypercars, GT3) worked out and set at the stop, asked or set by voice.
- 🇫🇷 **Stratégie à la voix** (on économise / on pousse / N arrêts / automatique) et **un arrêt de moins** quand une petite économie suffit.
- 🇬🇧 **Strategy by voice** and **one stop fewer** when a small saving is enough.
- 🇫🇷 **Mode Pitwall**, **overlay Radar**, **page ❓ AIDE**, question **trafic**, **effet radio** réglable, voix anglaises **Michael / Emma** (Kokoro).
- 🇬🇧 **Pitwall mode**, **Radar overlay**, **❓ HELP page**, **traffic** question, **radio effect** option, English voices **Michael / Emma** (Kokoro).
- 🇫🇷 **Records par voiture**, voiture arrêtée « dans 2 virages » (3 virages maxi), menu des stands plus fiable (pneus pluie non demandés, « Pneus mixtes », annule les pneus, plein / EV mieux compris), briefing corrigé au feu vert, plus de menu après le damier.
- 🇬🇧 **Records per car**, stopped cars called within 3 corners, more reliable pit menu, briefing corrected at the green flag.
- 🇫🇷 **Relais** : pilote et train de pneus par relais, relais à la souris, heure du jeu. **Atelier setup** : amortisseurs rapides et butées.
- 🇬🇧 **Stints**: driver and tyre set per stint, drag to resize, in-game time. **Setup workshop**: fast dampers and bump stops.

## 1.5.4
- 🇫🇷 **Overlays en jeu** : 8 blocs par-dessus le jeu (radio, delta, relatif, essence, compteur, pneus, classement, carte), à placer et à redimensionner directement sur l'écran, même en triple écran. Ctrl+Maj+O pour tout cacher. Hors d'Alt+Tab, un bloc décoché se ferme.
- 🇬🇧 **In-game overlays**: 8 blocks on top of the game (radio, delta, relative, fuel, dash, tyres, standings, map), placed and resized right on screen, triple screens included. Ctrl+Shift+O hides them all.
- 🇫🇷 **Radio comme un vrai ingé** : environ 3 fois moins de phrases en course (`sobriete.py`). Plus de remplissage ni de cours de pilotage en course (gardés pour les essais), phrases courtes (« Record perso, 1 minute 29,67 », « Contact, dégâts légers »), trafic multiclasse toutes les 4 minutes au plus, plus de redite après le spotter, remarques garage gardées pour le bilan.
- 🇬🇧 **Radio like a real engineer**: about 3 times fewer calls in races. No filler, no driving lessons mid-race, short calls, garage remarks kept for the post-race summary.
- 🇫🇷 **Drapeaux jaunes** seulement s'il y a une voiture arrêtée devant toi (plus d'option) ; **mot de fin** selon ta course ; « premier tour propre » seulement sans contact ni sortie ; conso inconnue en course mesurée sur les premiers tours.
- 🇬🇧 **Yellow flags** only when a car is stopped ahead; **finish message** matches your race; "clean first lap" only without contact or off.
- 🇫🇷 **Seul dans ta catégorie** : positions et écarts au général. **Watkins Glen** (le 90, les Esses, l'Inner Loop, l'Outer Loop, le Toe, le Heel) et **Indianapolis** (numéros officiels, « le virage relevé ») ; faux virage sur la ligne d'arrivée retiré de toutes les cartes.
- 🇬🇧 **Alone in your class**: overall positions and gaps. **Watkins Glen** and **Indianapolis** corner names; fake corner on the start line removed from all maps.
- 🇫🇷 **AC EVO** : le free roam met Apex en pause ; plus de rafale « la piste se refroidit » en quittant la course.
- 🇬🇧 **AC EVO**: free roam pauses Apex; no more "track cooling" burst when leaving the race.
- 🇫🇷 **Relais** coupé tout seul à l'arrivée ; **réglages** simplifiés (encouragements Oui / Non) ; reconnaissance (« Écart avec P11 », « pourcentage de dégâts ») ; **nouveau logo** ; plugin Stream Deck 0.5.1.
- 🇬🇧 **Stints** switch off at the flag; simpler **settings**; better speech recognition; **new logo**; Stream Deck plugin 0.5.1.

## 1.5.3
- 🇫🇷 **Radio moins bavarde** : beaucoup moins d'annonces « voiture plus lente devant » (une toutes les 2 minutes au plus), et elles disent maintenant « **tu es dans ses roues** dans 30 secondes ».
- 🇬🇧 **Less chatty radio**: far fewer "slower car ahead" calls (one every 2 minutes at most).
- 🇫🇷 **« Box, box ! »** : en plus de l'annonce « box ce tour », un rappel court juste avant l'entrée des stands.
- 🇬🇧 **"Box, box!"**: on top of the "box this lap" call, a short reminder just before the pit entry.
- 🇫🇷 **« Donne-moi la Vmax »** : ta vitesse max du tour, comparée au début de course (pratique après un contact).
- 🇬🇧 **"What's my top speed"**: your top speed this lap, compared with the start of the race (handy after contact).
- 🇫🇷 **Carte en plein écran** : bouton ⛶ sur la carte du circuit, idéal pour un petit 2e écran.
- 🇬🇧 **Full-screen track map**: ⛶ button on the track map, perfect for a small second screen.
- 🇫🇷 **Mode équipier** : relais, pneus, secteurs, place au général et pénalités de ton coéquipier, à l'écran et à la radio.
- 🇬🇧 **Teammate mode**: your teammate's stint, tyres, sectors, overall position and penalties, on screen and on the radio.
- 🇫🇷 **Relais** : durée des essais, de la qualif et de l'attente, pour que les heures des relais tombent juste (« Feu vert prévu vers 13h30 »).
- 🇬🇧 **Stints**: practice, qualifying and waiting time, so stint times are right ("Green light expected around 13:30").
- 🇫🇷 **Atelier setup** : l'essence de départ est aussi calculée pour le fichier **Qualif** (durée de la qualif ou nombre de tours lancés).
- 🇬🇧 **Setup workshop**: starting fuel is now also worked out for the **Qualifying** file (qualifying length or number of flying laps).
- 🇫🇷 **Stream Deck** : nouvel « Écran Apex », avec le rapport engagé en très grand et les drapeaux sur tout le Stream Deck (plugin 0.5, à télécharger à part).
- 🇬🇧 **Stream Deck**: new "Apex screen", your gear in huge digits and the flags on the whole Stream Deck (plugin 0.5, separate download).
- 🇫🇷 **Corrections** : « P3, tu es sur le podium » n'est plus répété, plus de « piste sèche » au début de la séance, menu des stands plus clair (« réservoir à 15 litres »), traductions à 100 %.
- 🇬🇧 **Fixes**: "P3, you're on the podium" no longer repeated, no more "track's drying" at the start of the session, clearer pit menu ("tank to 15 litres"), translations at 100 %.

## 1.5.2
- 🇫🇷 **Choix de la sortie son** : la radio peut passer dans ton casque, tes enceintes… (Réglages → Ingénieur).
- 🇬🇧 **Audio output choice**: the radio can play through your headset, speakers… (Settings → Engineer).
- 🇫🇷 **Noms des virages** sur les cartes : Brands Hatch, Barcelone, Laguna Seca pour commencer.
- 🇬🇧 **Corner names** on the maps: Brands Hatch, Barcelona, Laguna Seca to start with.
- 🇫🇷 **Page Comparer revue** : grande carte, mode suivi avec zoom, et une relecture commentée à la voix.
- 🇬🇧 **Compare page reworked**: big map, follow mode with zoom, and a voice-commented replay.
- 🇫🇷 **Pénalités** : Apex te dit quoi faire selon la pénalité reçue (drive-through, stop & go…) et te prévient avant une disqualification.
- 🇬🇧 **Penalties**: Apex tells you what to do for each penalty (drive-through, stop & go…) and warns you before a disqualification.
- 🇫🇷 **Réglages simplifiés** : moins de doublons, plus clairs.
- 🇬🇧 **Simpler settings**: fewer duplicates, clearer.
- 🇫🇷 **Moins de drapeaux jaunes** : seulement ceux devant toi, avec un délai de 10 s, et plus de « drapeaux levés » par défaut.
- 🇬🇧 **Fewer yellow flags**: only those ahead of you, with a 10 s delay, and no more "yellows cleared" by default.
- 🇫🇷 **Multiclasse** : moins d'annonces « voiture plus lente devant », et tu peux les couper (Réglages → Annonces de l'ingé).
- 🇬🇧 **Multiclass**: fewer "slower car ahead" calls, and you can turn them off (Settings → Engineer's calls).
- 🇫🇷 **Relais** : Apex suit bien ton coéquipier, et plus un autre joueur.
- 🇬🇧 **Stints**: Apex follows your teammate, not another player.
- 🇫🇷 **Atelier setup** : plus de réglage GT3 proposé en LMP2, radiateurs corrigés.
- 🇬🇧 **Setup workshop**: no more GT3 setup suggested in LMP2, radiators fixed.
- 🇫🇷 **Petites corrections** : coach réglé sur « essais et qualif » pour les nouveaux, félicitations de tour plus justes, « prépare 38 litres » compris.
- 🇬🇧 **Small fixes**: coach set to "practice and qualifying" for new players, fairer lap praise, "prepare 38 litres" understood.

## 1.5.1
- 🇫🇷 **Documents bloqués par Windows** : si Windows refuse qu'Apex écrive dans tes Documents (OneDrive non synchronisé, protection des dossiers de Windows Defender), Apex range maintenant tes réglages et tes setups dans un autre dossier au lieu de les perdre.
- 🇬🇧 **Documents blocked by Windows**: if Windows won't let Apex write to your Documents (OneDrive not synced, Windows Defender folder protection), Apex now stores your settings and setups in another folder instead of losing them.
- 🇫🇷 **Plus de sécurité avec LMU** : Apex ne pose plus de questions au jeu en arrière-plan, seulement celles dont il a besoin.
- 🇬🇧 **Safer with LMU**: Apex no longer asks the game things in the background, only what it needs.

## 1.5.0
- 🇫🇷 **Comparer mes tours, version pro** : panneaux Écart / Gaz / Frein / Vitesse, carte du circuit avec les deux voitures au même instant, lecture ▶ du tour (×1 / ×2 / ×4), et un conseil d'ingé virage par virage (« freine environ 10 m plus tard »). Tu peux aussi **partager tes tours** et importer ceux d'autres pilotes (fichier .apexlap).
- 🇬🇧 **Compare my laps, pro version**: Gap / Throttle / Brake / Speed panels, track map with both cars at the same moment, lap replay ▶ (×1 / ×2 / ×4), and an engineer tip for each corner ("brake about 10 m later"). You can also **share your laps** and import other drivers' laps (.apexlap file).
- 🇫🇷 **Atelier setup bien plus fin** : vraies limites de 16 voitures relevées dans LMU (plus jamais de valeur refusée par le jeu). L'atelier règle aussi les ressorts, les amortisseurs, le pincement et le TC Cut / TC Slip, et ne repropose plus un réglage qui t'a rendu plus lent. Les fichiers portent le nom de la voiture (« APEX Porsche 911 GT3 R Bahrain Course »), et seules la v1 et les 3 dernières versions sont gardées.
- 🇬🇧 **Much finer setup workshop**: real limits of 16 cars read from LMU (never again a value the game refuses). The workshop also tunes springs, dampers, toe and TC Cut / TC Slip, and never suggests again a change that made you slower. Files carry the car name, and only v1 plus the last 3 versions are kept.
- 🇫🇷 **Pluie** : sous la pluie, l'ingé te compare à tes tours sous la pluie, plus à ton record du sec.
- 🇬🇧 **Rain**: in the wet, the engineer compares you with your wet laps, not your dry record.
- 🇫🇷 **Tu choisis ce que l'ingé annonce** (Réglages → 📣 Annonces de l'ingé) : chronos et secteurs par séance, écarts en course, drapeaux jaunes, et un **bip** quand tu appuies sur le bouton radio.
- 🇬🇧 **You choose what the engineer calls out** (Settings → 📣 Engineer's calls): lap times and sectors per session, race gaps, yellow flags, and a **beep** when you press the radio button.
- 🇫🇷 **Relais** : un **mur des stands** en direct (pilote au volant, progression du relais, prochain pilote, carte, météo, tours du relais). Tu peux **envoyer la course à l'équipe** en un fichier, et le planning reste affiché même jeu fermé.
- 🇬🇧 **Stints**: a live **pit wall** (driver at the wheel, stint progress, next driver, map, weather, stint laps). **Send the race to your team** as a file, and the plan stays visible with the game closed.
- 🇫🇷 **Tableau de bord à ta façon** : une croix ✕ pour masquer chaque case, les boutons − / + pour la taille du circuit, et un menu ▾ pour changer de jeu.
- 🇬🇧 **Your own dashboard**: an ✕ to hide each panel, − / + for the track map size, and a ▾ menu to switch game.
- 🇫🇷 **Radio** : plus de faux drapeaux jaunes répétés, « C'est libre ! » du spotter, « Radio coupée » quand on coupe la radio, nouvelles questions comprises (« mon brake bias est bon ? », « dans quel état est ma voiture ? »), GTE, ABS et LMH bien prononcés.
- 🇬🇧 **Radio**: no more repeated fake yellow flags, "Clear!" from the spotter, "Radio off" when you turn the radio off, new questions understood ("is my brake bias good?", "what state is my car in?"), GTE, ABS and LMH pronounced properly.
- 🇫🇷 **Corrections** : tableau de bord bloqué quand Pimax Play est lancé, micro qui « n'entendait que du silence » avec certains casques.
- 🇬🇧 **Fixes**: dashboard stuck when Pimax Play is running, mic "only hearing silence" with some headsets.

## 1.4.5
- 🇫🇷 Atelier setup : la liste des setups ne se ferme plus toute seule (elle disparaissait dès que la radio défilait), et ton choix reste affiché jusqu'au clic sur « C'est ce setup qui est chargé dans le jeu ». Vaut pour toutes les listes déroulantes d'Apex.
- 🇬🇧 Setup workshop: the setup list no longer closes by itself (it vanished whenever the radio scrolled), and your choice stays until you click "This is the setup loaded in the game". Applies to every dropdown in Apex.

## 1.4.4
- 🇫🇷 Automobilista 2 affiché partout : l'écran d'attente et les « Premiers pas » le citent, avec le réglage à activer dans le jeu (Options → Système → Mémoire partagée → « Project CARS 2 »).
- 🇬🇧 Automobilista 2 shown everywhere: the waiting screen and "Getting started" mention it, with the setting to turn on in the game (Options → System → Shared Memory → "Project CARS 2").

## 1.4.3
- 🇫🇷 Nouveau jeu : **Automobilista 2**. Apex le détecte tout seul (dans AMS2 : Options → Système → Mémoire partagée → « Project CARS 2 »). Noms des pilotes, positions par catégorie, écarts, essence, pneus, freins, dégâts, drapeaux, voiture de sécurité, spotter, chronos et conseils de pilotage. Le menu des stands se règle dans le jeu.
- 🇬🇧 New game: **Automobilista 2**. Apex detects it by itself (in AMS2: Options → System → Shared Memory → "Project CARS 2"). Driver names, class positions, gaps, fuel, tyres, brakes, damage, flags, safety car, spotter, lap times and driving tips. The pit menu is set in the game.
- 🇫🇷 Conseils de pilotage en mots d'ingénieur, sans mètres ni km/h : « tu freines trop tôt, retarde ton point de freinage », « vitesse de passage en dessous de ta référence », « sortie timide, tu peux accélérer plus tôt ».
- 🇬🇧 Driving tips in engineer language, no metres or km/h: "you're braking too early, push your braking point later", "minimum speed below your reference", "hesitant exit, get on the power sooner".
- 🇫🇷 Radio : « pourquoi tu ne fais pas le plein ? » explique la stratégie au lieu de changer le menu ; « il manquera combien d'énergie pour finir ? » donne ce qui manque ; « je suis à combien du premier ? » et « à quelle distance de P8 ? » compris ; « tu peux répéter à quel tour je m'arrête ? » répond à la question ; un simple « OK » = « Reçu ».
- 🇬🇧 Radio: "why aren't you filling up?" explains the strategy instead of changing the menu; "how much energy short to finish?" gives the shortfall; "gap to the leader?" and "how far to P8?" understood; "repeat which lap I pit?" answers the question; a plain "OK" = "Copy".
- 🇫🇷 Moins de bavardage : drapeaux jaunes seulement devant toi (pas plus d'une fois par 45 s par secteur), un seul conseil d'économie par relais dans la bonne unité (énergie ou litres), « coup dur » une fois par incident.
- 🇬🇧 Less chatter: yellow flags only ahead of you (at most once per 45 s per sector), a single saving tip per stint in the right unit (energy or litres), "tough moment" once per incident.
- 🇫🇷 Corrections : « tour None » et « Stand réglé : . » ; atelier setup (le choix du setup revenait en arrière toutes les 3 s) ; analyse et conseils de setup remis à zéro quand tu changes de circuit, de voiture ou de jeu ; pas de « pénalité » ni de « on répare » après le damier ; mode équipier plus jamais en solo ; AC EVO : plus de « pneus comme neufs » (le jeu ne donne pas l'usure) ; pas de réglage proposé au-delà de « soft » / « max ».
- 🇬🇧 Fixes: "lap None" and an empty "Pit menu set"; setup workshop (the chosen setup jumped back every 3 s); driving analysis and setup tips reset when you change track, car or game; no "penalty" or "we'll repair" after the flag; teammate mode never offline; AC EVO: no more "tyres like new" (the game gives no wear); no setting suggested past "soft" / "max".
- 🇫🇷 Économie d'essence / d'énergie guidée : au lieu de « lève un peu plus tôt avant les freinages », l'ingé dit où : « lève le pied un peu plus tôt à la chicane du Mistral et à Signes, au bout des lignes droites » (les freinages après les plus longues lignes droites).
- 🇬🇧 Guided fuel / energy saving: instead of "lift a bit earlier before braking", the engineer says where: "lift a bit earlier into the Mistral chicane and Signes, at the end of the straights".
- 🇫🇷 Énergie virtuelle au stand plus sûre : consommation prudente (comme pour l'essence) et un tour de marge. Un arrêt imprévu (dégâts, changement de pilote) complète maintenant l'énergie si elle risque de manquer, au lieu de ne rien remettre. La décision « faut-il s'arrêter ? » utilise aussi la consommation prudente d'énergie.
- 🇬🇧 Safer virtual energy at the stop: cautious consumption (like fuel) and a full lap of margin. An unplanned stop (damage, driver change) now tops up the energy if it might run short, instead of adding nothing.
- 🇫🇷 Noms des virages aussi au Paul Ricard (S de la Verrerie, Camp, chicane du Mistral, Signes, double droite du Beausset, Bendor), à Daytona (International et West Horseshoe, Bus Stop) et à Road Atlanta (Esses, chicane).
- 🇬🇧 Corner names also at Paul Ricard (Verrerie, Le Camp, Mistral chicane, Signes, Beausset, Bendor), Daytona (International and West Horseshoe, Bus Stop) and Road Atlanta (Esses, chicane).
- 🇫🇷 Conseils de trajectoire, comparés à ton meilleur tour et dits comme un vrai ingé : « tu es loin de la corde, resserre ta trajectoire », « va chercher le vibreur à la corde », « tu sors trop large », « utilise toute la largeur en sortie ». Seulement quand ça te coûte du temps. Démarre au prochain meilleur tour enregistré.
- 🇬🇧 Line advice, compared to your best lap and phrased like a real engineer: "you're missing the apex", "use the apex kerb", "running wide on exit", "use all the track on exit". Only when it costs you time. Starts from your next recorded best lap.
- 🇫🇷 « État des pneus » compris même quand la reconnaissance entend « état des neufs », « état des peux »…
- 🇬🇧 "Tyre condition" (FR « état des pneus ») understood even when speech recognition mishears it.
- 🇫🇷 Overlay pour les streamers : ⚙️ → Affichage → « Copier le lien », puis source « Navigateur » dans OBS. Les messages radio de l'ingénieur s'affichent en bas du live (fond transparent), avec en option une petite barre position / écarts (?info=1).
- 🇬🇧 Stream overlay: ⚙️ → Layout → "Copy the link", then a "Browser" source in OBS. The engineer's radio messages show at the bottom of the stream (transparent background), with an optional small position / gaps bar (?info=1).
- 🇫🇷 Neutralisation (drapeau jaune général, voiture de sécurité) : si tu devais t'arrêter bientôt de toute façon, l'ingé te conseille de rentrer maintenant (l'arrêt coûte beaucoup moins de temps). Il prévient si les stands sont fermés et redit dès qu'ils ouvrent. Un conseil seulement : le menu n'est réglé que si tu dis « je rentre ».
- 🇬🇧 Neutralisation (full course yellow, safety car): if you were due to pit soon anyway, the engineer advises boxing now (the stop costs far less time). He warns if pits are closed and tells you when they open. Advice only: the menu is set only if you say "I'm pitting".
- 🇫🇷 Relais : « Mes courses ». Garde plusieurs courses préparées à l'avance (6h de Spa, 4h de Monza…) et recharge-les d'un clic.
- 🇬🇧 Stints: "My races". Keep several races prepared in advance (Spa 6h, Monza 4h…) and reload them in one click.
- 🇫🇷 Menu des stands « À la demande » par défaut : Apex ne règle plus le menu tout seul (essence, pneus, réparations) tant que tu ne lui demandes pas (« prépare l'arrêt »). Ceux qui avaient choisi « Auto » le gardent.
- 🇬🇧 Pit menu "On request" by default: Apex no longer sets the menu by itself (fuel, tyres, repairs) until you ask ("prepare the stop"). Those who had picked "Auto" keep it.
- 🇫🇷 « Combien de temps pour réparer ? » : l'ingé donne le temps de réparation de l'équipe de stand (lu dans LMU) et la durée estimée de l'arrêt. Seulement quand tu le demandes, pas d'annonce automatique.
- 🇬🇧 "How long to repair?": the engineer gives the pit crew's repair time (read from LMU) and the estimated stop length. Only when you ask, no automatic call.

## 1.4.2
- 🇫🇷 Setups : les setups Apex dont la note contenait « ≈ » n'apparaissaient pas dans la liste de LMU : corrigé (et plus jamais ce caractère).
- 🇬🇧 Setups: Apex setups whose note contained "≈" didn't show up in LMU's list: fixed (and that character is never written again).
- 🇫🇷 Voix : « spotter » enfin prononcé à la française ; une phrase coupée par le spotter n'est redite qu'une fois ; appuyer sur le bouton radio pour la faire taire ne déclenche plus « je n'ai pas compris ».
- 🇬🇧 Voice: a phrase cut by the spotter is repeated only once; pressing the radio button to silence her no longer triggers "I didn't get that".
- 🇫🇷 Relais : bouton « Nouvelle course » (efface nom, date, heure et indisponibilités, garde les pilotes). Mode équipier seulement pour une voiture pilotée par un autre humain (pas l'IA en solo).
- 🇬🇧 Stints: "New race" button (clears name, date, time and unavailability, keeps drivers). Teammate mode only for a car driven by another human (not the AI offline).
- 🇫🇷 Retours d'endurance : voiture plus rapide annoncée plus tôt (5 s derrière, 10 s quand un prototype arrive sur une GT, et le leader de ta catégorie qui va te prendre un tour) ; spotter plus réactif (phrases prêtes à l'avance, il coupe une info en cours au lieu d'attendre) ; drapeau jaune annoncé dans le bon secteur (et plus de jaune pour ta propre sortie) ; nouveau réglage « Temps perdu par virage aussi en course » (⚙️ Ingénieur) pour couper ces conseils en course.
- 🇬🇧 Endurance feedback: faster cars announced earlier (5 s behind, 10 s for a prototype closing on a GT, and the class leader about to lap you); quicker spotter (phrases pre-rendered, it cuts in over other info); yellow flags called in the right sector (and none for your own off); new "Corner time loss also in races" setting (⚙️ Engineer) to mute those tips in races.
- 🇫🇷 Planning des relais : nom de la course, date et heure de départ (les relais s'affichent avec les vraies heures), indisponibilités par pilote (« 21:50-22:50 ») prises en compte dans le plan et en course, frise du temps (une ligne par pilote), et bouton « Partager le planning » (Discord, ou directement le salon de l'équipe).
- 🇬🇧 Stint planner: race name, date and start time (stints shown with real clock times), per-driver unavailability ("21:50-22:50") used in the plan and live, a timeline (one row per driver), and a "Share the plan" button (Discord, or straight to the team channel).
- 🇫🇷 Mode équipier (endurance) : quand c'est un coéquipier qui roule, Apex suit votre voiture d'équipe au lieu d'afficher « En attente du jeu » : position, écarts avec les noms, temps au tour, arrêts, temps restant, sur le PC et le téléphone. L'ingé annonce les changements de place, les passages aux stands et les changements de pilote, et répond à « position ? », « écart ? », « il tourne en combien ? ». (Le jeu ne donne ni l'essence ni les pneus dans ce cas.)
- 🇬🇧 Teammate mode (endurance): when a teammate drives, Apex follows your team car instead of showing "Waiting for the game": position, gaps with names, lap times, stops, time left, on PC and phone. The engineer calls place changes, pit stops and driver changes, and answers "position?", "gap?", "lap times?". (The game gives neither fuel nor tyres in that case.)
- 🇫🇷 Partage Discord : bouton « Partager ce setup » dans l'atelier (copie le fichier et ouvre Discord, Ctrl+V dans #setups), « Partager » dans chaque débrief, et Discord s'ouvre tout seul après une copie (records, débriefs).
- 🇬🇧 Discord sharing: "Share this setup" in the workshop (copies the file and opens Discord, Ctrl+V in #setups), "Share" in each debrief, and Discord opens by itself after copying (records, debriefs).
- 🇫🇷 Équipe : ⚙️ → Discord (équipe), colle le webhook du salon de ton équipe et Apex y envoie tout seul les chronos, setups et le débrief en fin de course. Le lien reste sur ton PC.
- 🇬🇧 Team: ⚙️ → Discord (team), paste your team channel's webhook and Apex sends lap times, setups and the end-of-race debrief there by itself. The link stays on your PC.
- 🇫🇷 Style néon partout : records, débriefs, atelier setup, vue téléphone, fenêtre Fermer, et un léger halo sur les cases du tableau de bord.
- 🇬🇧 Neon style everywhere: records, debriefs, setup workshop, phone view, Close window, and a light glow on the dashboard cards.
- 🇫🇷 Planning des relais : style néon (cadres lumineux, une couleur par pilote dans le plan), et « Pilote 1 / Pilote 2 » au lieu de « Pilote 1 » deux fois quand les noms ne sont pas remplis.
- 🇬🇧 Stint planner: neon style (glowing frames, one colour per driver in the plan), and "Driver 1 / Driver 2" instead of "Driver 1" twice when names are empty.
- 🇫🇷 « Écart P10 » (sans vraie question) est compris : l'ingé donne l'écart avec la voiture P10 et son nom. Marche aussi avec « écart pé dix », « écart dixième ».
- 🇬🇧 "Gap P10" (not a full question) is understood: the engineer gives the gap to P10 and the driver's name.
- 🇫🇷 Noms des virages célèbres : « au Raidillon », « en sortie de la Parabolica », « limites de piste aux Esses »… au lieu de « virage 3 » (Spa, Le Mans, Monza, Interlagos pour commencer).
- 🇬🇧 Famous corner names: "into Raidillon", "Parabolica", "the Esses"… instead of "turn 3" (Spa, Le Mans, Monza, Interlagos to start with).
- 🇫🇷 Stratégie : plus de conseil essence pendant l'arrêt ni dans la minute qui suit (on entendait « économise » puis « tu as assez, pas besoin de t'arrêter » pendant le ravitaillement).
- 🇬🇧 Strategy: no fuel advice during the stop or in the minute after (you could hear "save fuel" then "you've got enough, no need to pit" while refuelling).
- 🇫🇷 « Écart » tout seul est compris même quand la reconnaissance l'entend mal (« et car », « écard », « les cartes »…).
- 🇬🇧 A lone "gap" (FR « écart ») is understood even when speech recognition mishears it.
- 🇫🇷 « Quel écart devant / derrière ? » : la réponse donne le pilote (« P4 Dupont est à 1,2 seconde devant »).
- 🇬🇧 "Gap ahead / behind?": the answer names the driver ("P4 Dupont is 1.2 seconds up the road").
- 🇫🇷 Places : quand la voiture devant s'arrête aux stands, abandonne ou s'arrête sur la piste, l'ingé le dit (« Tu récupères une place, Dupont s'arrête aux stands ») au lieu de te féliciter pour un dépassement.
- 🇬🇧 Places: when the car ahead pits, retires or stops on track, the engineer says so ("You pick up a place, Dupont is pitting") instead of congratulating you on an overtake.
- 🇫🇷 Réglages → Affichage : circuit en taille Normale, Grande ou Très grande, et choix des cases à afficher (pneus, météo, chronos, remarques de pilotage). Ce que tu masques laisse plus de place au circuit.
- 🇬🇧 Settings → Layout: track map Normal, Large or Extra large, and choose which cards to show (tyres, weather, lap times, driving notes). What you hide gives the map more room.
- 🇫🇷 Mises à jour : la nouvelle version se télécharge toute seule dans Apex, puis un bouton INSTALLER suffit. Apex se ferme, s'installe et se rouvre tout seul (rien ne s'installe sans ce clic). Le lien TÉLÉCHARGER reste là en secours.
- 🇬🇧 Updates: the new version downloads by itself inside Apex, then one INSTALL button is enough. Apex closes, installs and reopens by itself (nothing installs without that click). The DOWNLOAD link stays as a fallback.

## 1.4.1
- 🇫🇷 Micro : si la reconnaissance vocale n'arrive pas à ouvrir son fichier (« Unable to open file 'model.bin' »), Apex la retélécharge dans un dossier simple au lieu du cache Hugging Face, et explique quoi faire si l'antivirus la bloque.
- 🇬🇧 Mic: if speech recognition can't open its file ("Unable to open file 'model.bin'"), Apex downloads it again into a plain folder instead of the Hugging Face cache, and explains what to do if the antivirus blocks it.
- 🇫🇷 Réglages : cadres néon de couleur pour chaque section.
- 🇬🇧 Settings: coloured neon frames for each section.

## 1.4.0
- 🇫🇷 Nouveau : **planning des relais** (bouton RELAIS) pour l'endurance en équipe : pilotes, durée de course, relais en nombre de pleins (ex. 2 pleins chacun) ou en durée, pneus neufs au changement de pilote. En course, Apex annonce les changements de pilote au bon arrêt et recalcule le plan si un relais dure plus ou moins longtemps. Question : « qui roule après ? ».
- 🇬🇧 New: **stint planner** (STINTS button) for team endurance: drivers, race length, stints as a number of tanks (e.g. 2 each) or a length of time, new tyres at each driver change. In the race, Apex calls driver changes at the right stop and recalculates the plan if a stint runs longer or shorter. Question: "who's driving next?".
- 🇫🇷 Relais visibles sur le tableau de bord et sur la vue téléphone.
- 🇬🇧 Stints shown on the dashboard and the phone view.
- 🇫🇷 Bouton ⏻ : une vraie fenêtre « Fermer Apex Radio ? » (Annuler / Fermer) au lieu du double clic.
- 🇬🇧 ⏻ button: a proper "Close Apex Radio?" window (Cancel / Close) instead of the double click.
- 🇫🇷 Vue téléphone refaite, plus complète et lisible : écarts avec les noms, chronos (dernier, meilleur, record), essence en tours et prochain arrêt, températures et usure des 4 pneus, drapeaux jaune et bleu, 3 derniers messages.
- 🇬🇧 Phone view redone, fuller and easier to read: gaps with names, lap times (last, best, record), fuel in laps and next stop, temperature and wear of all 4 tyres, yellow and blue flags, last 3 messages.
- 🇫🇷 Bouton 📱 : QR code à scanner pour ouvrir Apex sur ton téléphone (même Wi-Fi), avec l'aide si ça ne s'ouvre pas (pare-feu Windows).
- 🇬🇧 📱 button: QR code to open Apex on your phone (same Wi-Fi), with help if it doesn't open (Windows firewall).

- 🇫🇷 Assetto Corsa EVO : quand tu gagnes du temps en coupant la piste, l'ingénieur te dit de lever le pied pour le rendre (sinon pénalité), puis confirme quand c'est rendu. Drapeau noir à rond orange (voiture trop abîmée) annoncé.
- 🇫🇷 Assetto Corsa EVO : classement complet en course (« où est P1 ? », écart avec le leader…), température idéale des pneus selon le type de pneu (pneus froids / trop chauds), annonces quand la piste se refroidit ou chauffe.
- 🇬🇧 Assetto Corsa EVO: full race order ("where is P1?", gap to the leader…), ideal tyre temperature by tyre type (cold / too hot tyres), calls when the track cools down or heats up.
- 🇫🇷 LMU : drapeaux jaunes locaux annoncés avec le secteur et le virage (« Drapeau jaune secteur 2, voiture arrêtée au virage 7 ! C'est devant toi, pas de dépassement. »), puis « Drapeaux jaunes levés ».
- 🇬🇧 LMU: local yellow flags called with the sector and the corner ("Yellow flag sector 2, car stopped at turn 7! It's ahead of you, no overtaking."), then "Yellows cleared".
- 🇬🇧 Assetto Corsa EVO: when you gain time cutting the track, the engineer tells you to lift to give it back (or it's a penalty), then confirms when it's done. Black and orange flag (car too damaged) called out.
- 🇫🇷 Le pilote reprend la parole : appuyer sur le bouton radio coupe l'ingénieur au milieu de sa phrase.
- 🇬🇧 Talk over the engineer: pressing the radio button cuts him off mid-sentence.
- 🇫🇷 Stands à la voix : « mets l'énergie virtuelle à 100 % au prochain arrêt », « fais le plein », « mets 40 litres » et « mets les pneus pluie » sont maintenant appliqués au menu des stands (avant : énergie calculée selon la conso et slicks).
- 🇬🇧 Pit orders by voice: "set virtual energy to 100% at the next stop", "fill it up", "put 40 litres" and "put the wet tyres on" are now applied to the pit menu (before: energy from consumption and slicks).
- 🇫🇷 LMU : changements de patinage TC (slip), coupure TC (cut) et cartographie moteur annoncés, comme le TC et la répartition de freinage.
- 🇬🇧 LMU: TC slip, TC cut and motor map changes called out, like TC and brake bias.
- 🇫🇷 « Pneus en température » annoncé même quand les freins restent un peu froids (Hypercar sur circuit peu freineur), et avertissement si les pneus n'arrivent pas à chauffer.
- 🇬🇧 "Tyres up to temperature" called even when the brakes stay a bit cold (Hypercar on a light-braking track), and a warning if the tyres can't warm up.
- 🇫🇷 Points écarts avec le nom du pilote : « P5 Dupont à 1,2 seconde devant ».
- 🇬🇧 Gap updates with the driver's name: "P5 Dupont 1.2 seconds ahead".
- 🇫🇷 La fenêtre radio affiche le nom de la voix choisie (Pierre, Jessica…).
- 🇬🇧 The radio window shows the chosen voice's name (Pierre, Jessica…).
- 🇫🇷 Dégâts : après un contact léger, l'ingénieur vérifie les vrais dégâts (aéro, suspensions) avant de parler : « Contact léger, rien de grave » au lieu d'annoncer des dégâts et de demander une réparation pour rien.
- 🇬🇧 Damage: after a light contact, the engineer checks the real damage (aero, suspension) before speaking: "Light contact, nothing serious" instead of calling damage and asking for a repair for nothing.
- 🇫🇷 Tour de référence : plus de remarque « tu freines plus tôt / moins vite au virage X » quand tu es en bagarre (voiture à moins de ~150 m devant ou ~100 m derrière pendant le virage ou juste avant).
- 🇬🇧 Reference lap: no more "you're braking earlier / slower in turn X" remarks while you're battling (a car within ~150 m ahead or ~100 m behind during or just before the corner).
- 🇫🇷 Énergie virtuelle / essence : quand il reste plusieurs arrêts, Apex ne met plus le plein complet à chaque fois. Il répartit ce qu'il reste à rouler sur les relais à venir (voiture plus légère, arrêts plus courts, même nombre d'arrêts).
- 🇬🇧 Virtual energy / fuel: with several stops left, Apex no longer fills to 100% every time. It splits what's left to drive over the coming stints (lighter car, shorter stops, same number of stops).
- 🇫🇷 Réglages ⚙ : choix du mode du menu des stands (Auto / À la demande / Off), sans devoir être en piste.
- 🇬🇧 Settings ⚙: pit menu mode (Auto / On request / Off), without having to be on track.
- 🇫🇷 Pénalités LMU : « Pénalité pour les limites de piste ! » quand la pénalité tombe (même si le jeu ne la compte pas tout de suite), et limites de piste annoncées en points comme dans le jeu (« 2 points sur 4 »).
- 🇬🇧 LMU penalties: "Track limits penalty!" when the penalty is given (even if the game doesn't count it right away), and track limits called in points like in the game ("2 of 4 points").
- 🇫🇷 Nouvelles icônes pour les boutons Réglages, Téléphone et Fermer.
- 🇬🇧 New icons for the Settings, Phone and Close buttons.

## 1.3.1
- 🇫🇷 Micro : si le fichier de reconnaissance vocale (dossier whisper) a été mal téléchargé, Apex le retélécharge tout seul au lieu de rester sans micro.
- 🇬🇧 Mic: if the speech recognition file (whisper folder) was badly downloaded, Apex downloads it again by itself instead of staying without a mic.
- 🇫🇷 Si Apex s'arrête au démarrage, la fenêtre d'erreur montre la cause (aussi enregistrée dans demarrage.txt) : envoie-la sur Discord.
- 🇬🇧 If Apex stops at startup, the error window shows the cause (also saved in demarrage.txt): send it on Discord.

## 1.3.0
- 🇫🇷 Nouveau : **tour de référence**. Apex garde ton meilleur tour propre pour chaque voiture et chaque circuit (freinage, vitesse mini, remise des gaz, virage par virage) et te dit en roulant quand tu t'en éloignes (« Virage 3 : tu freines 20 mètres plus tôt qu'à ton meilleur tour »). Questions : « où je peux gagner du temps ? », « analyse mon pilotage ».
- 🇬🇧 New: **reference lap**. Apex keeps your best clean lap for each car and track (braking point, minimum speed, throttle point, corner by corner) and tells you on track when you drift away from it ("Turn 3: you're braking 20 metres earlier than on your best lap"). Questions: "where can I gain time?", "analyse my driving".
- 🇫🇷 Arrière instable mieux détecté : contre-braquage et tête-à-queue sont repérés (un seul tête-à-queue suffit), et si tu dis « l'arrière glisse » ou « elle ne tourne pas », l'ingénieur te croit, te conseille et le reprend au garage.
- 🇬🇧 Unstable rear detected better: countersteer and spins are picked up (a single spin is enough), and if you say "the rear is sliding" or "it won't turn", the engineer believes you, gives a tip and takes it into the garage.
- 🇫🇷 Voitures plus lentes devant : l'annonce se base sur le rapprochement réellement mesuré et ton vrai rythme de course ; fini les voitures annoncées « dans 30 secondes » qu'on rattrapait un tour plus tard.
- 🇬🇧 Slower cars ahead: the call now uses the closing speed actually measured and your real race pace; no more cars called "in 30 seconds" that you only caught a lap later.
- 🇫🇷 Spotter : « dégagé » seulement quand la voiture est vraiment passée.
- 🇬🇧 Spotter: "clear" only once the car has really gone by.
- 🇫🇷 Assetto Corsa EVO : analyse du pilotage (blocages, patinage, sous/survirage), dégâts carrosserie ; corrigé : la place annoncée avait un rang d'avance.
- 🇬🇧 Assetto Corsa EVO: driving analysis (lock-ups, wheelspin, under/oversteer), bodywork damage; fixed: the announced position was one place too high.
- 🇫🇷 Assetto Corsa EVO, corrigé : durée des courses au nombre de tours (une course de 4 tours n'est plus annoncée « 12 minutes, 6 tours »), plus de message d'essence après l'arrivée, plus de fausse météo LMU, plus de « Contact ! » répété, plus d'« atelier setup » (il n'existe que pour LMU). « À quelle distance est P1 ? » répond avec l'écart devant ou derrière.
- 🇬🇧 Assetto Corsa EVO, fixed: race length by lap count (a 4-lap race is no longer announced as "12 minutes, 6 laps"), no more fuel message after the finish, no more fake LMU weather, no more repeated "Contact!", no more "setup workshop" (LMU only). "How far is P1?" answers with the gap ahead or behind.
- 🇫🇷 Réglages → Ingénieur : « Conseils de pilotage en piste », à décocher si tu ne veux pas de conseils en roulant (l'ingénieur répond toujours si tu demandes).
- 🇬🇧 Settings → Engineer: "Driving tips on track", untick it if you don't want tips while driving (the engineer still answers if you ask).
- 🇫🇷 Assetto Corsa EVO : après le 1er tour, il donne ta place sans parler de places gagnées ou perdues (le jeu ne donne pas la place sur la grille).
- 🇬🇧 Assetto Corsa EVO: after lap 1 it gives your position without talking about places gained or lost (the game doesn't give the grid position).
- 🇫🇷 Assetto Corsa EVO et iRacing : Apex ne peut pas régler le menu des stands de ces jeux, il te dit donc quoi mettre (« Arrêt dans 3 tours. Règle le menu des stands dans le volant : 18 litres, 4 pneus neufs »).
- 🇬🇧 Assetto Corsa EVO and iRacing: Apex can't set these games' pit menu, so it tells you what to set ("Pit stop in 3 laps. Set the pit menu on your wheel: 18 litres, four new tyres").
- 🇫🇷 Tour invalidé : annoncé tout de suite, avec le virage (« Tour invalidé au virage 4 »), au lieu d'attendre la ligne d'arrivée.
- 🇬🇧 Lap invalidated: called straight away, with the corner ("Lap invalidated at turn 4"), instead of waiting for the finish line.
- 🇫🇷 Course multiclasse : les conseils du tour de référence ne se déclenchent plus quand tu es dans le trafic ; les écarts « il revient de 5 secondes par tour » ne s'emballent plus sur un seul tour raté, et les places annoncées sont celles de ta catégorie ; un accident avec plusieurs chocs ne fait plus répéter « Contact ! ».
- 🇬🇧 Multiclass racing: reference-lap tips no longer fire when you're in traffic; "he's closing by 5 seconds a lap" no longer overreacts to a single bad lap, and positions are your class positions; a crash with several hits no longer repeats "Contact!".
- 🇫🇷 Tableau de bord sur un écran peu haut (2e écran, portable, zoom Windows 125-150 %) : les pneus et la carte ne sont plus écrasés, la page défile.
- 🇬🇧 Dashboard on a short screen (second screen, laptop, Windows zoom 125-150 %): tyres and map are no longer squashed, the page scrolls.
- 🇫🇷 Assetto Corsa EVO : pénalité (drapeau noir) et avertissement de la direction de course (drapeau noir et blanc) annoncés.
- 🇬🇧 Assetto Corsa EVO: penalty (black flag) and race-control warning (black and white flag) are called out.
- 🇫🇷 Tour de référence : en course, pas de conseil avant le 3e tour et au plus un toutes les 2 minutes.
- 🇬🇧 Reference lap: in races, no tips before lap 3 and at most one every 2 minutes.
- 🇫🇷 Menus déroulants redessinés : ils apparaissent maintenant dans tes vidéos (OBS, barre de jeu).
- 🇬🇧 Redesigned drop-down menus: they now show up in your videos (OBS, Game Bar).
- 🇫🇷 Voix : « GT3 » et « LMP2 » bien prononcés ; « séance terminée » au damier des essais et qualifs.
- 🇬🇧 Voice: "GT3" and "LMP2" pronounced properly; "session over" at the chequered flag in practice and qualifying.
- 🇫🇷 Drapeau bleu : « Drapeau bleu, voiture plus rapide derrière, laisse-la passer » (en course comme en essais).
- 🇬🇧 Blue flag: "Blue flag, faster car behind, let it through" (in races and practice).
- 🇫🇷 Réglages → Ingénieur : « Ton prénom ». L'ingénieur t'appelle de temps en temps par ton prénom (« Laurent, 2 places de plus… »).
- 🇬🇧 Settings → Engineer: "Your first name". The engineer calls you by your first name now and then ("Laurent, 2 places gained…").
- 🇫🇷 Reconnaissance vocale : les phrases inventées sur un bruit (« Sous-titres réalisés par la communauté d'Amara.org ») sont ignorées.
- 🇬🇧 Speech recognition: phrases made up from noise ("Subtitles by the Amara.org community") are ignored.
- 🇫🇷 Réglages → Dépannage : bouton « Copier mon journal » (il se colle avec Ctrl+V sur Discord). Le journal n'est plus effacé au lancement : les 20 derniers sont gardés dans Documents\Apex Radio\journaux, et relancer Apex pendant qu'il tourne n'efface plus celui en cours.
- 🇬🇧 Settings → Troubleshooting: "Copy my log" button (paste it with Ctrl+V on Discord). The log is no longer wiped at launch: the last 20 are kept in Documents\Apex Radio\journaux, and starting Apex while it's running no longer wipes the current one.
- 🇫🇷 Freins : « en température » seulement dans leur vraie plage (environ 400 °C pour les freins carbone, 300 °C pour l'acier), au lieu de 250 °C.
- 🇬🇧 Brakes: "up to temperature" only in their real window (about 400 °C for carbon brakes, 300 °C for steel), instead of 250 °C.
- 🇫🇷 Si le serveur plante ou que tu es éjecté de la session, Apex se met en attente au lieu de répéter les dernières alertes.
- 🇬🇧 If the server crashes or you're kicked from the session, Apex goes on standby instead of repeating the last warnings.
- 🇫🇷 Corrigé : l'annonce des voitures plus rapides qui arrivent derrière plantait en multiclasse ; en Hypercar, le menu des stands refaisait parfois le plein d'énergie complet ; plus d'annonce « va le chercher » une fois ta course finie.
- 🇬🇧 Fixed: the faster-car-behind warning crashed in multiclass; in a Hypercar, the pit menu sometimes did a full energy refill; no more "go get him" once your race is over.

## 1.2.14
- 🇫🇷 Nouveau : Apex Radio fonctionne aussi avec **Assetto Corsa EVO** ! Le jeu lancé est reconnu tout seul. Dans AC EVO : briefing et plan d'essence, positions gagnées/perdues, chronos et records, temps restant, spotter, carte du circuit, écarts devant/derrière, pneus et freins froids, dégâts, limiteur et drapeaux. Pas encore dans AC EVO : le menu des stands automatique, l'atelier setup et l'analyse du pilotage.
- 🇬🇧 New: Apex Radio now also works with **Assetto Corsa EVO**! The running game is detected automatically. In AC EVO: briefing and fuel plan, places gained/lost, lap times and records, time left, spotter, track map, gaps ahead/behind, cold tyres and brakes, damage, pit limiter and flags. Not yet in AC EVO: automatic pit menu, setup workshop and driving analysis.
- 🇫🇷 🌍 Apex Radio parle maintenant allemand, espagnol, italien, néerlandais et portugais (interface, voix et reconnaissance vocale).
- 🇬🇧 🌍 Apex Radio now speaks German, Spanish, Italian, Dutch and Portuguese (interface, voice and speech recognition).
- 🇫🇷 Réglages → Jeu : choisis « Mon jeu » (Le Mans Ultimate ou Assetto Corsa EVO) pour le bouton de lancement et le lancement automatique.
- 🇬🇧 Settings → Game: pick "My game" (Le Mans Ultimate or Assetto Corsa EVO) for the launch button and auto-launch.
- 🇫🇷 Records : un menu permet de choisir le jeu (tous, LMU ou AC EVO).
- 🇬🇧 Records: a menu lets you pick the game (all, LMU or AC EVO).
- 🇫🇷 Corrigé : l'atelier n'affichait plus l'historique des versions (et le bouton « Revenir à ») une fois le jeu fermé pour les setups ELMS/WEC, et le bilan setup de fin de course ne s'affichait pas.
- 🇬🇧 Fixed: the workshop no longer showed the version history (and the "Go back to" button) for ELMS/WEC setups once the game was closed, and the end-of-race setup summary didn't show.
- 🇫🇷 Voitures plus lentes devant : l'annonce arrive environ 30 secondes avant de les rattraper (au lieu de 2 secondes d'écart), avec le virage où tu vas les doubler (« GT3 plus lente devant, tu la rattrapes dans 30 secondes, au virage 7 »).
- 🇬🇧 Slower cars ahead: the call now comes about 30 seconds before you catch them (instead of a 2-second gap), with the turn where you'll pass them ("Slower GT3 ahead, you'll catch it in 30 seconds, at turn 7").
- 🇫🇷 Briefing d'avant-course : avant le départ, l'ingénieur fait le point (durée, nombre de tours, arrêts prévus, essence ou énergie à mettre, météo). Il te prévient si tu pars avec trop ou pas assez d'essence (« Il te faut 42 litres au départ. Tu as 70 litres, tu peux en enlever 28 »). Questions : « combien d'essence pour la course ? », « briefing ».
- 🇬🇧 Pre-race briefing: before the start, the engineer runs through race length, laps, planned stops, fuel or energy to start with, and weather. He warns you if you're carrying too much or too little fuel ("You need 42 litres at the start. You have 70 litres, you can take off 28"). Questions: "how much fuel for the race?", "briefing".
- 🇫🇷 Limiteur : « Limiteur ! » si tu entres dans les stands sans l'avoir mis.
- 🇬🇧 Pit limiter: "Pit limiter!" if you enter the pit lane without it.
- 🇫🇷 Sortie des stands : l'ingénieur te prévient si une voiture arrive au moment où tu ressors (« Attention en sortie, Hypercar qui arrive, reste sur ta ligne »), ou que la sortie est dégagée. Le bout de la voie des stands est appris à ta première sortie sur chaque circuit.
- 🇬🇧 Pit exit: the engineer warns you if a car is coming as you rejoin ("Careful on exit, Hypercar coming, hold your line"), or tells you the exit is clear. The end of the pit lane is learned on your first exit at each track.
- 🇫🇷 Économie d'essence : si économiser un peu par tour permet de faire un arrêt de moins (même sur une course à plusieurs arrêts, et aussi en énergie virtuelle), l'ingénieur te le propose (« Si tu économises 0,2 litre par tour, on fait 1 arrêt au lieu de 2 »).
- 🇬🇧 Fuel saving: if saving a little each lap means one stop fewer (also on multi-stop races and with virtual energy), the engineer suggests it ("Save 0.2 litres a lap and we make 1 stop instead of 2").
- 🇫🇷 Atelier setup plus malin : les problèmes sont regroupés (un sous-virage dans 4 virages = 1 cran de plus qu'un seul virage), le plus coûteux est traité en premier, et 3 changements d'équilibre au maximum à la fois pour savoir ce qui a aidé.
- 🇬🇧 Smarter setup workshop: problems are grouped (understeer in 4 corners gets a bigger change than in one), the costliest is fixed first, and at most 3 balance changes at once so you can tell what helped.
- 🇫🇷 Bilan du setup : après 3 tours avec une nouvelle version, l'ingénieur la compare à la précédente (chrono, problèmes disparus ou apparus) et te dit de la garder ou de revenir en arrière (bouton dans l'atelier).
- 🇬🇧 Setup review: after 3 laps on a new version, the engineer compares it with the previous one (lap time, problems gone or new) and tells you to keep it or go back (button in the workshop).
- 🇫🇷 Virages lents / rapides : sous-virage ou survirage dans les virages rapides corrigé à l'aileron, dans les virages lents aux barres antiroulis.
- 🇬🇧 Slow / fast corners: understeer or oversteer in fast corners is fixed with the wing, in slow corners with the anti-roll bars.
- 🇫🇷 Freins : écopes de frein proposées quand les freins sont trop chauds ou trop froids.
- 🇬🇧 Brakes: brake ducts suggested when the brakes run too hot or too cold.
- 🇫🇷 Blocages de roues : dans 1 ou 2 virages, conseil de pilotage (pas de réglage) ; dans beaucoup de virages, l'ABS d'abord, puis la pression de freinage, la répartition seulement en dernier et une seule fois par circuit ; blocages arrière corrigés au différentiel. Plus d'analyse des blocages avec pneus ou freins froids, plus de va-et-vient sur la répartition, et 3 tours d'attente après un changement avant de juger.
- 🇬🇧 Wheel lock-ups: in 1 or 2 corners, a driving tip (no setup change); in many corners, ABS first, then brake pressure, brake bias only as a last resort and once per track; rear lock-ups fixed with the diff. Lock-ups are ignored on cold tyres or brakes, no more back-and-forth on the bias, and 3 laps' wait after a change before judging.
- 🇫🇷 Voitures plus lentes : le moment et le virage de la rencontre sont maintenant calculés avec ta vraie vitesse le long du tour (lente en virage, rapide en ligne droite), et plus avec la vitesse du moment. Beaucoup plus juste.
- 🇬🇧 Slower cars: when and where you'll catch them is now worked out from your real speed around the lap (slow in corners, fast on straights) instead of your speed at that instant. Much more accurate.
- 🇫🇷 Corrigé : sur les voitures à énergie virtuelle (GT3, Hypercars), Apex réglait par erreur la ligne « FUEL RATIO » au lieu de l'énergie, et un arrêt imprévu (crevaison) remettait de l'énergie. Maintenant, l'énergie est réglée sur la bonne ligne, et sur un arrêt imprévu alors que l'essence suffit, on n'en remet pas.
- 🇬🇧 Fixed: on virtual-energy cars (GT3, Hypercars), Apex was setting the "FUEL RATIO" line instead of the energy, and an unplanned stop (puncture) added energy. Energy now goes on the right line, and an unplanned stop adds none when the fuel is enough.
- 🇫🇷 Corrigé : « répare pas, juste le pneu » était compris comme « répare tout ». Maintenant : pas de réparation, et seul le pneu crevé est changé (« juste les pneus » : les quatre).
- 🇬🇧 Fixed: "don't repair, just the tyre" was understood as "repair everything". Now: no repairs, and only the punctured tyre is changed ("just the tyres": all four).
- 🇫🇷 Briefing : il ne prend plus le compte à rebours de la grille (1 minute) pour la durée de la course, et il n'utilise plus la conso d'une autre voiture sur le même circuit.
- 🇬🇧 Briefing: no longer mistakes the grid countdown (1 minute) for the race length, and no longer uses another car's consumption on the same track.
- 🇫🇷 Fin de course : l'ingénieur annonce exactement les réglages que l'atelier propose (et dit quand rien ne peut être changé), au lieu de conseils généraux que l'atelier ne pouvait pas toujours appliquer. Plus de solutions de rechange quand un réglage est déjà au bout (barre antiroulis de l'autre essieu, aileron).
- 🇬🇧 End of session: the engineer now reads out exactly the changes the workshop suggests (and says when nothing can be changed), instead of general advice the workshop couldn't always apply. More fallbacks when a setting is already at its limit (other axle's anti-roll bar, wing).
- 🇫🇷 Atelier : la durée de course s'enregistre dès qu'on la change, et la durée mesurée au départ ne compte plus la grille (30 min restaient 32).
- 🇬🇧 Workshop: race length is saved as soon as you change it, and the length measured at the start no longer includes the grid (30 min became 32).
- 🇫🇷 Réglages : la langue se choisit dans un menu déroulant (plus besoin de cliquer plusieurs fois sur le bouton).
- 🇬🇧 Settings: pick the language from a drop-down list (no more clicking the button several times).
- 🇫🇷 Atelier : quand LMU remet un réglage à son ancienne valeur (Apex avait dépassé la plage permise, ex. carrossage déjà au minimum), Apex retient la butée et ne le repropose plus. Valeurs proposées plus claires (« ≈ -1,4 deg » ou « +1 cran »).
- 🇬🇧 Workshop: when LMU puts a setting back to its old value (Apex went past the allowed range, e.g. camber already at its minimum), Apex remembers the limit and stops suggesting it. Clearer suggested values ("≈ -1.4 deg" or "+1 click").
- 🇫🇷 Stream Deck : dossier Tchat à 14 messages (salut, bonne course, bien joué, oups, lag, à +…).
- 🇬🇧 Stream Deck: Chat folder with 14 messages (hi, good race, nice move, oops, lag, see you…).
- 🇫🇷 Voitures plus lentes : sur les petits circuits, l'annonce arrive au plus 40 % d'un tour avant (environ 20 s pour un tour de 50 s) au lieu de 30 s, pour rester juste.
- 🇬🇧 Slower cars: on short tracks, the call comes at most 40% of a lap ahead (about 20 s for a 50 s lap) instead of 30 s, to stay accurate.

## 1.2.13
- 🇫🇷 Nouvelles questions : « comment vont mes freins ? », « limites de piste ? », « mon tour est valide ? », « qui est le leader ? », « c'est qui devant / derrière ? », « combien d'arrêts j'ai fait ? », « il y a un drapeau ? », « combien de voitures dans ma catégorie ? », « est-ce que je suis rapide ? ».
- 🇬🇧 New questions: "how are my brakes?", "track limits?", "is my lap valid?", "who's leading?", "who's ahead / behind?", "how many stops have I made?", "any flags?", "how many cars in my class?", "am I fast?".
- 🇫🇷 Ordres pour l'arrêt (« change les deux pneus arrière », « répare », « pas d'essence ») : le menu des stands est réglé tout de suite, plus besoin d'attendre l'approche de l'arrêt.
- 🇬🇧 Pit orders ("change the two rears", "repair", "no fuel") now set the pit menu right away instead of waiting for the stop.
- 🇫🇷 « Annule » / « laisse tomber » : oublie les ordres donnés pour le prochain arrêt (ou seulement les pneus / l'essence) et remet le plan d'Apex dans le menu des stands.
- 🇬🇧 "Cancel" / "never mind": drops your orders for the next stop (or just tyres / fuel) and puts Apex's plan back in the pit menu.
- 🇫🇷 Correctifs : température des freins juste (LMU la donne en kelvins), « pneus et freins prêts » annoncé au bon moment, lecture du menu des stands réessayée si LMU n'est pas prêt.
- 🇬🇧 Fixes: correct brake temperature (LMU reports it in kelvin), "tyres and brakes ready" called at the right time, pit menu read retried if LMU isn't ready.

## 1.2.12
- 🇫🇷 Ton de la radio au choix (⚙️ Réglages → Ingénieur) : Sobre (juste l'info), Radio d'équipe ou Détendu. L'ingénieur varie aussi beaucoup plus ses phrases pour moins se répéter.
- 🇬🇧 Pick your radio tone (⚙️ Settings → Engineer): Plain (just the info), Team radio or Laid-back. The engineer also varies his phrases a lot more so he repeats himself less.
- 🇫🇷 Pneus au stand, un par un : « change juste les deux avant », « les pneus gauches », « seulement l'arrière droit », « garde les pneus ».
- 🇬🇧 Tyres at the stop, one by one: "just change the fronts", "the left tyres", "only the rear right", "keep the tyres".
- 🇫🇷 Plus d'infos en course : écarts avec les voitures devant et derrière, conseils de setup. La fréquence suit ton niveau d'encouragements.
- 🇬🇧 More info during the race: gaps to the cars ahead and behind, setup tips. How often depends on your encouragement level.
- 🇫🇷 Fin de course : s'il ne manque qu'un peu d'essence, l'ingénieur te dit d'économiser au lieu de t'appeler au stand.
- 🇬🇧 End of race: if you're only slightly short on fuel, the engineer tells you to save instead of calling you in.
- 🇫🇷 Correctifs : température des pneus identique à celle du jeu, « pneus froids » seulement quand ils le sont vraiment, « répare mais sans essence » bien compris, nouvel ordre « pas d'essence », « drapeau jaune » au lieu de « neutralisation ».
- 🇬🇧 Fixes: tyre temperature now matches the game, "cold tyres" only when they really are, "repair but no fuel" understood, new "no fuel" order, "yellow flag" wording.

## 1.2.11
- 🇫🇷 Correctif : le spotter et l'analyse du setup refonctionnent (depuis la 1.2.10, ils ne recevaient plus assez de données quand le jeu occupait le processeur).
- 🇬🇧 Fix: the spotter and setup analysis work again (since 1.2.10, they weren't getting enough data while the game was using the CPU).
- 🇫🇷 Reconnaissance vocale au choix (⚙️ Réglages → Radio et volant) : Rapide, ou Précise, qui te comprend nettement mieux mais répond un peu plus lentement (1,5 Go à télécharger la première fois).
- 🇬🇧 Choose your voice recognition (⚙️ Settings → Radio & wheel): Fast, or Precise, which understands you much better but answers a bit slower (1.5 GB download the first time).
- 🇫🇷 Météo à venir : « il va pleuvoir ? », « la météo pour la course ? », « c'est pour les qualifs ou la course ? » donnent le risque de pluie et quand.
- 🇬🇧 Weather forecast: "will it rain?", "weather for the race?", "for qualifying or the race?" give the rain chance and when.
- 🇫🇷 Quand tu parles à quelqu'un d'autre micro ouvert, l'ingénieur ne te récite plus tout le point : il te demande de reposer ta question.
- 🇬🇧 When you talk to someone else with the mic open, the engineer no longer reads the whole update: he asks you to repeat your question.

## 1.2.10
- 🇫🇷 Bouton radio au choix : rester appuyé pour parler, ou appuyer une fois : l'ingénieur arrête d'écouter tout seul quand tu as fini ta phrase (tu peux aussi réappuyer pour couper). ⚙️ Réglages → Radio et volant.
- 🇬🇧 Radio button your way: hold to talk, or press once: the engineer stops listening by itself when you finish your sentence (or press again). ⚙️ Settings → Radio & wheel.
- 🇫🇷 Dans le Gestionnaire des tâches, Apex s'appelle maintenant « Apex Radio » (avec son logo) au lieu de « Python ».
- 🇬🇧 In Task Manager, Apex now shows as "Apex Radio" (with its logo) instead of "Python".
- 🇫🇷 L'ingénieur te comprend mieux : plus de façons de poser tes questions (« quel temps il fait », « je tourne en combien », « fais-moi le point », « où je perds du temps », « prépare-moi l'arrêt »…) et une meilleure reconnaissance des mots de course. Il varie aussi ses phrases (attaque, défense, écarts, tours rapides, pneus chauds, box) pour moins se répéter.
- 🇬🇧 The engineer understands you better: more ways to ask your questions and better recognition of racing words. He also varies his phrases (attack, defend, gaps, quick laps, warm tyres, box) so he repeats himself less.
- 🇫🇷 ⚙️ Réglages : une petite partie « ❤️ Soutenir Apex Radio » avec Ko-fi (offrir un café) et Patreon.
- 🇬🇧 ⚙️ Settings: a small "❤️ Support Apex Radio" section with Ko-fi (buy me a coffee) and Patreon.
- 🇫🇷 Atelier setup, LMP2 : tu roules en ELMS mais tu n'as qu'un setup WEC (ou l'inverse) ? Apex convertit la copie APEX pour ta version (même voiture, Oreca 07) au lieu de créer un fichier qui ne colle pas. Dans la liste, chaque setup affiche sa version (WEC / ELMS), ceux de ta voiture en premier.
- 🇬🇧 Setup workshop, LMP2: driving the ELMS car with only a WEC setup (or the other way round)? Apex converts the APEX copy to your version (same car, Oreca 07). The list shows each setup's version (WEC / ELMS), yours first.
- 🇫🇷 Prononciation : les GTE sont maintenant annoncées « LM GTE », pour ne plus les confondre avec les GT3.
- 🇬🇧 Pronunciation (French voice): GTE cars are now called "LM GTE" so they're not mixed up with GT3.
- 🇫🇷 Questions : « il remonte derrière ? », « je reprends du temps devant ? » donnent maintenant l'évolution de l'écart (par tour, et dans combien de tours il sera sur toi). Reconnaissance vocale plus précise, et fin de course mieux annoncée (« C'est le dernier tour »). Apex garde tes 30 dernières questions sur ton PC pour qu'on puisse améliorer la compréhension (rien n'est envoyé).
- 🇬🇧 Questions: "is he closing behind?", "am I gaining on the car ahead?" now give the gap trend (per lap, and in how many laps). More accurate speech recognition, better end-of-race answers. Apex keeps your last 30 questions on your PC to help improve recognition (nothing is sent).
- 🇫🇷 Tu peux maintenant demander une voiture précise : « où est P6 ? », « P2 roule plus vite que moi ? », « dans quel secteur P6 est plus rapide ? », « le sixième revient ? ». L'ingénieur donne l'écart, son rythme comparé au tien et le secteur où il te prend du temps.
- 🇬🇧 You can now ask about a specific car: "where's P6?", "is P2 quicker than me?", "which sector is P6 faster in?". The engineer gives the gap, his pace vs yours and the sector where he's quicker.
- 🇫🇷 « L'état de mes pneus ? » : réponse plus claire (comme neufs, en bon état, usés…), gomme restante, pneu le plus usé, température par rapport à l'idéal (froids, bons, trop chauds) et avant/arrière.
- 🇬🇧 "How are my tyres?": clearer answer (like new, good, worn…), rubber left, most worn tyre, temperature vs ideal and front/rear balance.
- 🇫🇷 Lancer LMU en VR : dans ⚙️ Réglages → Jeu, « Mode de lancement » permet de choisir Normal, VR – SteamVR ou VR – OpenXR (ou de laisser Steam demander). Idée d'un membre du Discord, merci !
- 🇬🇧 Launch LMU in VR: ⚙️ Settings → Game → "Launch mode": Normal, VR – SteamVR or VR – OpenXR (or let Steam ask). Idea from a Discord member, thanks!
- 🇫🇷 Performances : Apex tourne en priorité basse (le jeu passe toujours avant), la reconnaissance vocale utilise au plus 4 cœurs, et le tableau de bord se met en veille quand la fenêtre est réduite.
- 🇬🇧 Performance: Apex runs at low priority (the game always comes first), speech recognition uses at most 4 cores, and the dashboard idles when its window is minimized.

## 1.2.9
- 🇫🇷 L'ingénieur parle mieux français : « une place », « 1 tour », « 3 minutes », « 2,3 secondes », « suspension avant droite », « à moins d'une seconde », et une meilleure prononciation de setup, ELMS, Hypercar et GT3. Les dégâts aéro ne dépassent plus 100 %.
- 🇬🇧 Better French from the engineer: correct agreements (places, laps, minutes, seconds), "less than a second", and better pronunciation of setup, ELMS, Hypercar and GT3. Aero damage no longer goes above 100 %.
- 🇫🇷 Atelier setup : Apex trouve tout seul LMU installé sur un autre disque ou une autre bibliothèque Steam. Sinon, un bouton « 📁 Choisir le dossier de LMU » permet de l'indiquer.
- 🇬🇧 Setup workshop: Apex now finds LMU installed on another drive or Steam library. Otherwise, a "📁 Choose the LMU folder" button lets you point to it.

## 1.2.8
- 🇫🇷 Lancer LMU : un bouton « ▶ Lancer LMU » en haut du tableau de bord (et dans les Premiers pas) démarre Le Mans Ultimate par Steam. Option dans ⚙️ Réglages → Jeu : lancer LMU automatiquement à l'ouverture d'Apex.
- 🇬🇧 Launch LMU: a "▶ Launch LMU" button at the top of the dashboard (and in Getting started) starts Le Mans Ultimate through Steam. Option in ⚙️ Settings → Game: launch LMU automatically when Apex opens.
- 🇫🇷 Secours si une mise à jour pose problème : ⚙️ Réglages → Version propose « ↩ Revenir à la version précédente » (installe-la par-dessus, tes réglages, records et setups sont gardés). Si Apex s'arrête au démarrage, une fenêtre propose d'ouvrir la page des versions, et un raccourci « Apex Radio - versions precedentes » est dans le menu Démarrer.
- 🇬🇧 Fallback if an update goes wrong: ⚙️ Settings → Version offers "↩ Go back to the previous version" (install it over this one, your settings, records and setups are kept). If Apex stops while starting, a window offers to open the versions page, and an "Apex Radio - versions precedentes" shortcut is in the Start menu.
- 🇫🇷 Correction : quand tu fermes LMU, Apex le voit bien (le voyant « LMU connecté » s'éteint).
- 🇬🇧 Fix: when you close LMU, Apex now notices (the "LMU connected" light turns off).

## 1.2.7
- 🇫🇷 Records : un bouton « 📋 Partager sur Discord » sur chaque record copie un message tout prêt (circuit, catégorie, chrono, secteurs) à coller dans #chronos-laptimes.
- 🇬🇧 Records: a "📋 Share on Discord" button on each record copies a ready-made message (track, class, lap time, sectors) to paste in #chronos-laptimes.
- 🇫🇷 Premiers pas : au premier lancement, une petite liste guide les nouveaux (bouton radio, test de la voix, « tu m'entends ? », lancer LMU).
- 🇬🇧 Getting started: on first launch, a short checklist guides new users (radio button, voice test, "can you hear me?", start LMU).
- 🇫🇷 Gros « J'ÉCOUTE… » bien visible en bas de l'écran quand tu appuies sur le bouton radio (puis « JE RÉFLÉCHIS… »).
- 🇬🇧 Big "LISTENING…" banner at the bottom of the screen while you hold the radio button (then "THINKING…").
- 🇫🇷 Messages de l'ingénieur en couleur : rouge pour les alertes, orange pour la stratégie, vert pour les encouragements.
- 🇬🇧 Colour-coded engineer messages: red for alerts, orange for strategy, green for encouragement.
- 🇫🇷 En essais et en qualif, les tuiles Écarts et Arrêt deviennent « Mon rythme » (meilleur tour, écart au record) et « Potentiel » (tour idéal, temps à gagner).
- 🇬🇧 In practice and qualifying, the Gaps and Pit stop tiles become "My pace" (best lap, gap to record) and "Potential" (ideal lap, time to gain).
- 🇫🇷 Carte du circuit plus compacte et derniers tours de la séance affichés sous les chronos.
- 🇬🇧 More compact track map, and the session's last laps shown under the lap times.
- 🇫🇷 Encouragements « Motivant » plus présents : l'ingénieur t'encourage aussi au fil des tours, même seul ou loin derrière après un accident (bon tour, régularité, remontée…), à chaque tour sur les longs circuits.
- 🇬🇧 "Hype" encouragement is more present: the engineer also cheers you on lap after lap, even alone or far behind after an accident (good lap, consistency, comeback…), every lap on long tracks.
- 🇫🇷 Volant : correction pour les volants qui apparaissent deux fois dans Windows (ex. Fanatec) : le bouton radio est maintenant bien détecté en jeu. Merci à l'utilisateur qui l'a signalé !
- 🇬🇧 Wheel: fix for wheels that show up twice in Windows (e.g. Fanatec): the radio button is now detected in game. Thanks to the user who reported it!
- 🇫🇷 Interface plus claire : en haut, seulement les 3 boutons de course (🔊 Radio, 🤫 Silence, 👀 Spotter, allumés ou éteints) ; tous les réglages (voix, volume, encouragements, micro, bouton radio, raccourcis, couleur, langue) sont rangés dans le panneau ⚙️ Réglages. Les pneus affichent « – » au lieu de -273 °C quand le jeu ne donne pas encore leurs données.
- 🇬🇧 Cleaner interface: only the 3 race buttons stay at the top (🔊 Radio, 🤫 Quiet, 👀 Spotter, lit or dimmed); all settings (voice, volume, encouragement, mic, radio button, shortcuts, colour, language) are in the ⚙️ Settings panel. Tyres show "–" instead of -273 °C when the game hasn't sent their data yet.
- 🇫🇷 Encouragements réglables : menu 💬 dans le tableau de bord, Discret (juste les infos), Normal ou Motivant (plus souvent et plus varié).
- 🇬🇧 Adjustable encouragement: 💬 menu on the dashboard, Low-key (info only), Normal or Hype (more often, more varied).
- 🇫🇷 Places gagnées : après le 1er tour (« Bon départ, tu as gagné 3 places ! ») et pendant la course à chaque place gagnée ou perdue (sauf autour des arrêts aux stands).
- 🇬🇧 Places gained: after lap 1 ("Good start, you gained 3 places!") and during the race for every place gained or lost (except around pit stops).

## 1.2.6
- 🇫🇷 Raccourcis : choisis un bouton du volant, d'une box ou une touche du clavier pour allumer ou couper le spotter, la radio ou le mode silence, sans quitter la piste (carte Radio → « Raccourcis »).
- 🇬🇧 Shortcuts: pick a wheel button, button box or keyboard key to turn the spotter, the radio or quiet mode on and off without leaving the track (Radio card → "Shortcuts").
- 🇫🇷 Couleur de l'appli : choisis la couleur du tableau de bord avec le menu 🎨 (bleu, orange, vert, rouge, violet, jaune, blanc). La vue téléphone suit aussi.
- 🇬🇧 App colour: pick the dashboard colour with the 🎨 menu (blue, orange, green, red, purple, yellow, white). The phone view follows too.
- 🇫🇷 Raccourcis : choisis un bouton du volant, de ta box ou une touche du clavier pour allumer ou couper le spotter, la radio ou le mode silence, sans quitter la piste (carte Radio → « Raccourcis »).
- 🇬🇧 Shortcuts: pick a wheel button, button box or keyboard key to turn the spotter, the radio or quiet mode on and off without leaving the track (Radio card → "Shortcuts").
- 🇫🇷 Couleur de l'application : choisis-la avec le menu 🎨 en haut du tableau de bord (bleu, orange, vert, rouge, violet, jaune, blanc). La vue téléphone suit.
- 🇬🇧 App colour: pick it from the 🎨 menu at the top of the dashboard (blue, orange, green, red, purple, yellow, white). The phone view follows.
- 🇫🇷 Correction : le nom des setups créés par Apex indique la version du setup de départ (WEC ou ELMS), et plus celle de la voiture. Un setup WEC créé pendant qu'on roule en LMP2 ELMS s'appelle bien « APEX … WEC … ».
- 🇬🇧 Fix: setups created by Apex are now named after the base setup's version (WEC or ELMS), not the car's. A WEC setup created while driving the ELMS LMP2 is now correctly named "APEX … WEC …".

## 1.2.5
- 🇫🇷 Pneus et freins froids : au départ de la course et à chaque sortie des stands, l'ingénieur te prévient (« pneus froids, freins froids »), puis te dit quand tout est en température : « tu peux attaquer ! ».
- 🇬🇧 Cold tyres and brakes: at the race start and every time you leave the pits, your engineer warns you ("cold tyres, cold brakes"), then tells you when everything is up to temperature: "you can push now!".
- 🇫🇷 LMP2 version ELMS ou WEC : dès le garage, l'ingénieur te dit dans quelle voiture tu es, et tu peux lui demander « je suis en ELMS ou en WEC ? ». C'est aussi écrit sur le tableau de bord.
- 🇬🇧 LMP2, ELMS or WEC version: from the garage, your engineer tells you which car you're in, and you can ask "am I in ELMS or WEC?". It's also shown on the dashboard.
- 🇫🇷 Setup de la mauvaise voiture : si le setup chargé a été fait pour l'autre version (par exemple un setup LMP2 standard sur la LMP2 ELMS), Apex te prévient. Les setups créés par Apex portent maintenant la version dans leur nom (« APEX Spa ELMS Course.svm »).
- 🇬🇧 Setup for the wrong car: if the loaded setup was made for the other version (for example a standard LMP2 setup on the ELMS LMP2), Apex warns you. Setups created by Apex now include the version in their name ("APEX Spa ELMS Course.svm").
- 🇫🇷 Micro : si Windows n'a pas de micro « par défaut » (par exemple avec un casque Xbox), Apex prend tout seul le premier micro trouvé, et le message d'erreur explique quoi vérifier.
- 🇬🇧 Microphone: if Windows has no "default" mic (for example with an Xbox headset), Apex picks the first mic it finds, and the error message explains what to check.

## 1.2.4
- 🇫🇷 Choix de la voix (menu 🎙️ du tableau de bord) : en français Jessica, Pierre ou Siwis ; en anglais LJ, Kristin, John ou Northern. La nouvelle voix se télécharge une fois (60 à 115 Mo) pendant que l'ancienne continue de parler, puis elle se présente. Le choix est gardé, et l'ingénieur se présente avec son nom.
- 🇬🇧 Choose the voice (🎙️ menu on the dashboard): French Jessica, Pierre or Siwis; English LJ, Kristin, John or Northern. The new voice downloads once (60 to 115 MB) while the old one keeps talking, then introduces itself. Your choice is kept, and the engineer uses their own name.

## 1.2.3
- 🇫🇷 Jessica répond toujours : « tu m'entends ? » → « Oui, je t'entends, cinq sur cinq ». Elle répond aussi à bonjour, merci, « qui es-tu ? », « qu'est-ce que tu sais faire ? », l'heure… même hors de la voiture. Une question qu'elle ne comprend pas en piste donne le point complet au lieu de rester sans réponse.
- 🇬🇧 Jessica always answers: "can you hear me?" → "Yes, I hear you loud and clear". She also replies to hello, thanks, "who are you?", "what can you do?", the time… even out of the car. A question she doesn't understand on track gets the full update instead of no answer.
- 🇫🇷 Écarts avec les voitures devant et derrière : Jessica t'encourage comme une vraie ingénieure (« continue comme ça », « pousse, il perd du temps », « mets-lui la pression », « ne lâche rien, défends »…), avec des phrases qui changent à chaque fois.
- 🇬🇧 Gaps to the cars ahead and behind: Jessica now coaches you like a real engineer ("keep it up", "push, he's losing time", "put the pressure on", "don't give up, defend"…), with phrases that change each time.
- 🇫🇷 Atelier setup : si tu roules avec le setup d'usine, Apex te le dit clairement et t'explique quoi faire (l'enregistrer dans le garage de LMU, par exemple sous le nom « Base »), au lieu de « choisis un setup ».
- 🇬🇧 Setup workshop: if you're driving the default setup, Apex now says so clearly and tells you what to do (save it in the LMU garage, for example as "Base"), instead of "choose a setup".
- 🇫🇷 Réparations à la radio : « pas de réparation », « enlève les réparations », « répare la voiture »… Jessica change le menu des stands (même s'il était déjà réglé) et répond à « il faut réparer ? ». « L'écart avec la voiture devant » donne bien la voiture devant (avant, elle répondait parfois avec celle de derrière).
- 🇬🇧 Repairs by radio: "no repairs", "remove the repairs", "fix the car"… Jessica changes the pit menu (even if it was already set) and answers "do we need repairs?". "Gap to the car ahead" now really gives the car ahead (it sometimes answered with the car behind).
- 🇫🇷 Après le drapeau à damier, plus d'appel « Box, box » ni de réglage du menu des stands. « 1 litre » au singulier.
- 🇬🇧 After the chequered flag, no more "Box, box" calls or pit menu changes.
- 🇫🇷 Jessica prévient quand tu vas rattraper une voiture plus lente (« GT3 plus lente devant, à 2 secondes, tu la rattrapes au virage 4 »). Limites de piste annoncées à chaque avertissement. Drapeau à damier et récap quand TOI tu finis (plus quand le 1er finit). Plus de « on répare la voiture » à cause des dégâts d'une session précédente.
- 🇬🇧 Jessica warns you when you're about to catch a slower car ("Slower GT3 ahead, 2 seconds, you'll catch it at turn 4"). Track limits announced on every warning. Chequered flag and recap when YOU finish (not when the leader does). No more "we fix the car" because of damage from a previous session.
- 🇫🇷 Réparations : Apex choisit « Tout réparer » quand la suspension ou une roue est touchée, et « Réparer la carrosserie » pour de la tôle ou de l'aéro. À la radio : « tout réparer » ou « répare la carrosserie ».
- 🇬🇧 Repairs: Apex picks "Repair all" when suspension or a wheel is damaged, and bodywork only for body or aero damage. By radio: "fix everything" or "fix the bodywork".
- 🇫🇷 Arrêt au stand : Jessica te fait rouler jusqu'au dernier tour possible (avant, elle gardait une réserve d'un demi-tour et te faisait souvent rentrer un tour trop tôt). Course au temps : elle compte le tour en plus quand le 1er passe la ligne après 0:00, et l'essence à mettre est calculée de façon plus prudente.
- 🇬🇧 Pit stop: Jessica now keeps you out until the last possible lap (she used to keep half a lap in reserve and often called you in one lap early). Timed races: she counts the extra lap when the leader crosses the line after 0:00, and the fuel to add is calculated more cautiously.
- 🇫🇷 Le numéro de version est affiché en petit à côté du logo (tableau de bord et vue téléphone).
- 🇬🇧 The version number is shown in small print next to the logo (dashboard and phone view).

## 1.2.2
- 🇫🇷 Atelier setup : indiquer le setup chargé dans le jeu n'efface plus l'analyse qui vient d'être faite. Les réglages proposés par Jessica (barre antiroulis, carrossage…) apparaissent bien dans l'atelier.
- 🇬🇧 Setup workshop: choosing the setup loaded in the game no longer wipes the analysis just made, so Jessica's suggestions (anti-roll bar, camber…) now show up in the workshop.

## 1.2.1
- 🇫🇷 La fin de l'installation lance Apex Radio en mode course (la démo reste dans le menu Démarrer). Lancer Apex Radio pendant qu'une démo tourne arrête la démo et démarre le mode course.
- 🇬🇧 The end of the setup starts Apex Radio in race mode (the demo stays in the Start menu). Starting Apex Radio while the demo runs stops the demo and starts race mode.

## 1.2.0
- 🇫🇷 **Vraie fenêtre Apex Radio**, intégrée à l'appli : logo Apex dans la barre de titre et la barre des tâches, plus aucune trace de navigateur.
- 🇫🇷 Fermer la fenêtre la cache (la radio continue) ; relancer Apex Radio ou cliquer sur l'icône près de l'horloge la rouvre. Pour quitter : bouton ⏻ ou « Quitter » dans le menu de l'icône.
- 🇫🇷 **Tes données ont leur dossier** : Documents\Apex Radio (records, débriefs, réglages, carburant). Reprises automatiquement de l'ancienne version, conservées en cas de mise à jour ou de réinstallation.
- 🇫🇷 Un seul Apex Radio à la fois : le relancer rouvre simplement sa fenêtre.
- 🇬🇧 **Real Apex Radio window**, built into the app: Apex logo in the title bar and taskbar, no more browser.
- 🇬🇧 Closing the window hides it (the radio keeps going); start Apex Radio again or click the tray icon to reopen it. To quit: ⏻ button or "Quit" in the tray menu.
- 🇬🇧 **Your data has its own folder**: Documents\Apex Radio (records, debriefs, settings, fuel). Taken over from the old version automatically, kept across updates and reinstalls.
- 🇬🇧 Only one Apex Radio at a time: starting it again just reopens its window.

## 1.1.1
- 🇫🇷 RECORDS et DÉBRIEFS s'ouvrent dans la fenêtre Apex (plus de page de navigateur), avec un bouton « ← Tableau de bord » pour revenir.
- 🇬🇧 RECORDS and DEBRIEFS open inside the Apex window (no more browser page), with a "← Dashboard" button to go back.

## 1.1.0
- 🇫🇷 Apex Radio s'ouvre dans **sa propre fenêtre** (plus d'onglet de navigateur), avec son icône dans la barre des tâches.
- 🇫🇷 **Icône Apex près de l'horloge** : clic pour rouvrir le tableau de bord, clic droit pour Radio, Silence, vue téléphone, journal, Quitter. Fermer la fenêtre n'arrête plus la radio.
- 🇫🇷 Nouveau lanceur **ApexRadio.exe** ; relancer Apex Radio quand il tourne déjà rouvre simplement la fenêtre.
- 🇬🇧 Apex Radio opens in **its own window** (no more browser tab), with its icon in the taskbar.
- 🇬🇧 **Apex icon next to the clock**: click to reopen the dashboard, right-click for Radio, Quiet, phone view, log, Quit. Closing the window no longer stops the radio.
- 🇬🇧 New **ApexRadio.exe** launcher; starting Apex Radio while it's running just reopens the window.

## 1.0.1
- 🇫🇷 Apex Radio vérifie maintenant s'il existe une nouvelle version au démarrage et affiche un bandeau avec le lien de téléchargement (tableau de bord et vue téléphone). Installe simplement le nouveau setup par-dessus l'ancien.
- 🇬🇧 Apex Radio now checks for a new version at startup and shows a banner with the download link (dashboard and phone view). Just install the new setup over the old one.

## 1.0.0
- Première version / first release.
