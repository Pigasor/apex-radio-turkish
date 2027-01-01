// Tests des petits outils du Worker (sans Cloudflare) : node --test test/
import assert from "node:assert/strict";
import { test } from "node:test";
import { aleatoire, cheminSur, contenuSetup, echapper, empreinte, nomFichier, texte } from "../src/index.js";

test("texte : une ligne propre, dans les bornes", () => {
  assert.equal(texte("  Spa   Francorchamps\n", 80), "Spa Francorchamps");
  assert.equal(texte("x", 80, 2), null);
  assert.equal(texte("a".repeat(81), 80), null);
  assert.equal(texte(42, 80), null);
});

test("retour après connexion : seulement un chemin du site", () => {
  assert.equal(cheminSur("/compte"), "/compte");
  assert.equal(cheminSur("/relier-apex?etat=abc"), "/relier-apex?etat=abc");
  for (const mauvais of ["https://pirate.example/", "//pirate.example", "/\\pirate.example", "compte", "/a b", null]) {
    assert.equal(cheminSur(mauvais), null, String(mauvais));
  }
});

test("nom de fichier : sans chemin, seulement une extension de setup", () => {
  assert.equal(nomFichier("../../APEX Spa Course.svm"), "APEX Spa Course.svm");
  assert.equal(nomFichier("C:\\Users\\laure\\setup.json"), "setup.json");
  assert.equal(nomFichier("virus.exe"), null);
  assert.equal(nomFichier(".svm"), null);
  assert.equal(nomFichier("réglage<script>.ini"), "réglage_script_.ini");
});

test("contenu de setup : du texte, 64 Ko au plus, sans le nom du compte Windows", () => {
  assert.equal(contenuSetup("//VEH=C:\\Users\\laure\\Documents\\x.VEH\r\n[GENERAL]"), "//VEH=C:\\Users\\…\\Documents\\x.VEH\r\n[GENERAL]");
  assert.equal(contenuSetup("binaire\u0000"), null);
  assert.equal(contenuSetup("x".repeat(64 * 1024 + 1)), null);
  assert.equal(contenuSetup(""), null);
});

test("échappement HTML et jetons", async () => {
  assert.equal(echapper(`<b a="1">'&`), "&lt;b a=&quot;1&quot;&gt;&#39;&amp;");
  const a = aleatoire(32);
  assert.match(a, /^[A-Za-z0-9_-]{43}$/);
  assert.notEqual(a, aleatoire(32));
  assert.equal(await empreinte("abc"), "ungWv48Bz-pBQUDeXa4iI7ADYaOWF3qctBD_YfIAFa0");
});
