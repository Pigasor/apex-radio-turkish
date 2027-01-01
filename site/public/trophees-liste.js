// Les 21 trophées d'Apex Radio, comme dans trophees.py (Apex) : identifiant, icône, seuils, nom et ce qu'il faut faire (FR / EN).
// Sert au Worker (vérifier ce qu'Apex envoie) et aux pages du site (afficher). tests/test_trophees.py (Apex) vérifie que
// les deux listes restent pareilles. Un seuil : trophée simple (compte pour 1) ; trois : bronze / argent / or (comptent pour 3).
export const TROPHEES = [
  { id: "contact", icone: "📻", seuils: [1], nom: ["Contact radio", "Radio check"], quoi: ["Une première séance avec Apex", "A first session with Apex"] },
  { id: "tuto", icone: "🎓", seuils: [1], nom: ["Tuto bouclé", "Tutorial done"], quoi: ["Finir le tuto de 5 minutes", "Finish the 5-minute tutorial"] },
  { id: "course1", icone: "🏁", seuils: [1], nom: ["Première course", "First race"], quoi: ["Finir une course avec Apex", "Finish a race with Apex"] },
  { id: "rouleur", icone: "🔄", seuils: [100, 1000, 5000], nom: ["Rouleur", "Lap runner"], quoi: ["Tours bouclés", "Laps completed"] },
  { id: "heures", icone: "⏱️", seuils: [10, 50, 100], nom: ["Heures de vol", "Flight hours"], quoi: ["Heures au volant", "Hours at the wheel"] },
  { id: "habitue", icone: "📅", seuils: [10, 50, 100], nom: ["Habitué", "Regular"], quoi: ["Courses terminées", "Races finished"] },
  { id: "globe", icone: "🌍", seuils: [5, 15, 30], nom: ["Globe-trotter", "Globetrotter"], quoi: ["Circuits différents", "Different tracks"] },
  { id: "collection", icone: "🚗", seuils: [3, 10, 20], nom: ["Collectionneur", "Collector"], quoi: ["Voitures différentes", "Different cars"] },
  { id: "podium", icone: "🏅", seuils: [1, 10, 50], nom: ["Podium", "Podium"], quoi: ["Podiums en course", "Race podiums"] },
  { id: "victoire", icone: "🏆", seuils: [1, 10, 25], nom: ["Victoire", "Winner"], quoi: ["Victoires", "Wins"] },
  { id: "remontada", icone: "📈", seuils: [3, 8, 15], nom: ["Remontada", "Comeback"], quoi: ["Places gagnées dans une même course", "Places gained in one race"] },
  { id: "endurance", icone: "🌙", seuils: [1, 3, 6], nom: ["Endurance", "Endurance"], quoi: ["Durée d'une course, en heures", "Length of one race, in hours"] },
  { id: "box", icone: "🔧", seuils: [10, 50, 200], nom: ["Box box", "Box box"], quoi: ["Arrêts au stand", "Pit stops"] },
  { id: "atelier", icone: "🛠️", seuils: [1, 10, 50], nom: ["Atelier setup", "Setup workshop"], quoi: ["Setups faits par l'atelier", "Setups made by the workshop"] },
  { id: "partage", icone: "📤", seuils: [1, 10, 50], nom: ["Partageur", "Sharer"], quoi: ["Tours, courses ou setups partagés", "Laps, races or setups shared"] },
  { id: "chrono", icone: "⚡", seuils: [1, 25, 100], nom: ["Chrono", "Stopwatch"], quoi: ["Records perso battus", "Personal bests beaten"] },
  { id: "propre", icone: "✨", seuils: [1, 10, 25], nom: ["Course propre", "Clean race"], quoi: ["Courses sans contact ni tête-à-queue", "Races without contact or spin"] },
  { id: "relais", icone: "🤝", seuils: [1, 5, 20], nom: ["Relayeur", "Stint driver"], quoi: ["Relais en équipe", "Team stints"] },
  { id: "bavard", icone: "💬", seuils: [10, 100, 500], nom: ["Bavard", "Chatterbox"], quoi: ["Questions posées à l'ingé", "Questions asked to the engineer"] },
  { id: "multijeux", icone: "🎮", seuils: [2, 3, 5], nom: ["Multi-jeux", "Multi-game"], quoi: ["Jeux différents avec Apex", "Different games with Apex"] },
  { id: "defi", icone: "🗓️", seuils: [1, 2, 3], nom: ["Défi de la semaine", "Weekly challenge"], quoi: ["Participer, finir sur le podium, gagner", "Take part, finish on the podium, win"] },
];

export const MAX = TROPHEES.reduce((n, t) => n + t.seuils.length, 0); // 57

// Rôles Discord selon le nombre de trophées (palier 1 à 5) ; rôles à part : Vainqueur (1 victoire), Marathonien (100 h).
export const PALIERS = [
  { n: 3, nom: "Rookie" },
  { n: 12, nom: "Pilote" },
  { n: 25, nom: "Pilote confirmé" },
  { n: 40, nom: "Pro" },
  { n: 57, nom: "Légende" },
];

/** Palier atteint avec ce nombre de trophées : 0 (pas encore de rôle) à 5 (Légende). */
export function palier(total) {
  return PALIERS.filter((p) => total >= p.n).length;
}
