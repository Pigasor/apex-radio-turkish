# Apex Radio pour Stream Deck

Plugin Stream Deck pour [Apex Radio](https://github.com/ApexRadio/apex-radio) (Windows). Il parle à l'appli
Apex Radio sur le même PC (`http://127.0.0.1:8765`, ou le port suivant libre jusqu’à 8775 : il le trouve tout seul), rien ne passe par Internet.

Touches : Radio (parler), Info en direct (place, essence, écarts, box, temps au tour), Écran Apex (rapport en très grand
sur tout le Stream Deck, couleur des drapeaux), Spotter oui/non,
Mode silence, Radio oui/non, Répète, Question (phrase au choix), Lancer LMU.

Construire : `npm install` puis `npm run pack` → `dist/com.apexradio.streamdeck.streamDeckPlugin`
(double-clic pour l'installer). Nécessite Apex Radio 1.2.11 ou plus récent.
