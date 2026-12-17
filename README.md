# Animats 3D — simulation de bancs et de vols coordonnés

Simulation en Python de groupes d'animaux artificiels (« animats » ou « boids ») en 3D.
Chaque animat suit des règles **purement locales** (évitement, alignement, cohésion) et
un comportement de groupe **émerge** : banc de poissons, vol d'oiseaux.

Le projet couvre le **tronc commun** du sujet, les deux **extensions recommandées** et
l'**extension optionnelle** :
- §3.2 : modèle dynamique (forces, masse, traînée, rayon de courbure minimal) ;
- §3.1 : obstacles sphériques, prédateurs (fuite des proies, chasse, capture) ;
- §4.1 : application PyQt6 avec un panneau de curseurs pour piloter la simulation en temps réel.

---

## Installation

Python 3.10 ou plus récent. Depuis la racine du projet (exemple sous Windows) :

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Sous macOS ou Linux, l'activation se fait avec `source .venv/bin/activate`.

---

## Lancer la simulation

Toutes les commandes se lancent **depuis la racine du projet**, avec `python -m`
(sinon Python ne trouve pas les modules `animats` et `extensions`).

### Application avec panneau de contrôle (PyQt6)

```
python -m animats.application                         # paramètres par défaut
python -m animats.application configs/2_banc.json     # paramètres d'un fichier
```

La fenêtre contient la scène 3D et un panneau latéral :

| Élément | Rôle |
|---|---|
| Curseurs α_ev, α_al, α_co, r_p, θ_p | modifient les règles et la perception **pendant** la simulation |
| Curseur α_fuite | intensité de la fuite face aux prédateurs |
| Distance préférée d* | affiche `d* = √(α_ev / α_co)`, avec une alerte si `d* ≥ r_p` |
| Lecture / Pause, Réinitialiser | contrôle de la simulation |
| Animat témoin | l'animat 0 en orange foncé, ses voisins perçus en jaune |
| Charger / Enregistrer | lire un fichier JSON, ou sauvegarder les paramètres réglés aux curseurs |
| État | numéro du pas, ordre du groupe, proies restantes et captures |

Les curseurs modifient directement le dictionnaire de paramètres utilisé par la
simulation. Comme `pas_simulation` le relit à chaque pas, un changement agit dès le pas
suivant, sans redémarrer.

### Affichage 3D seul

```
python -m animats.visualisation configs/2_banc.json
```

| Commande | Effet |
|---|---|
| Espace | pause / reprise |
| R | recommencer la simulation |
| T | mode animat témoin |
| Clic gauche + glisser | tourner autour du cube |
| Molette | zoomer |
| Maj + glisser | déplacer le point de vue |
| Échap | fermer |

Le titre de la fenêtre affiche le numéro du pas, l'**ordre du groupe**
(1 = tous dans la même direction, environ 0 = désordre) et, avec des prédateurs,
le nombre de proies restantes et de captures.

### Export vidéo

```
python -m animats.export configs/8_complet.json
```

Produit `sorties/simu_3d.mp4` (1000 pas, environ 33 s à 30 images par seconde) et
`sorties/simu_3d.json`, qui contient **tous** les paramètres utilisés. Ce fichier permet
de rejouer exactement la même simulation, grâce à la graine aléatoire.

### Tests

```
python -m animats.initialisation
python -m animats.voisinage
python -m animats.simulation
```

Le dernier test lance 1000 pas avec deux prédateurs et vérifie que
proies restantes + proies capturées = nombre de proies au départ.

---

## Configurations fournies (`configs/`)

Un fichier JSON n'a besoin de contenir que les paramètres qui changent : les autres
prennent leur valeur par défaut (`PARAMS_DEFAUT` dans `animats/config.py`).
Une clé inconnue (faute de frappe) provoque une erreur explicite.

| Fichier | Ce qu'il montre |
|---|---|
| `1_defaut.json` | fichier vide : tous les paramètres par défaut, petits groupes dispersés |
| `2_banc.json` | réglage final : un seul banc compact et aligné |
| `3_vision_360.json` | le même banc avec θ_p = 180° : plus d'angle mort |
| `4_dynamique.json` | extension §3.2 : masse, traînée, virages plus larges |
| `5_obstacle.json` | extension §3.1 : le banc contourne une sphère |
| `6_predateurs.json` | extension §3.1 : deux prédateurs chassent le banc |
| `7_predateurs_sans_fuite.json` | idem, mais les proies ne fuient pas (comparaison) |
| `8_complet.json` | banc, deux obstacles et deux prédateurs ensemble |

---

## Organisation du code

```
animats/                 tronc commun
├── config.py            paramètres par défaut, lecture et écriture JSON
├── initialisation.py    positions et vitesses initiales
├── voisinage.py         recherche des voisins : KDTree + cône de perception
├── regles.py            évitement, alignement, cohésion
├── integration.py       schéma d'Euler semi-implicite + bornes v_min, v_max, a_max
├── bords.py             force de rappel près des murs + rebond de sécurité
├── simulation.py        un pas de simulation complet (pas_simulation)
├── visualisation.py     affichage 3D (vispy)
├── export.py            export vidéo MP4 + JSON
└── application.py       §4.1 : fenêtre PyQt6 avec panneau de contrôle
extensions/
├── dynamique.py         §3.2 : forces, traînée, contrainte de courbure
├── obstacles.py         §3.1 : répulsion des obstacles + filet de sécurité
└── predateurs.py        §3.1 : fuite, choix de cible, chasse, capture
configs/                 jeux de paramètres (JSON)
sorties/                 exemple de vidéo + sa configuration
```

L'état est stocké dans des tableaux NumPy de forme `(n, 3)` : positions `X` et
vitesses `V` des proies, positions `P` et vitesses `W` des prédateurs.
Les angles sont stockés en degrés dans les fichiers JSON (plus lisible) et convertis
en cosinus juste avant le test du cône de perception.

---

## Modèle (tronc commun)

**Voisinage (§1.2).** Un `cKDTree` trouve les paires d'animats à distance au plus `r_p`,
en O(N log N) au lieu de O(N²). Les paires sont ensuite orientées dans les deux sens,
car la perception n'est pas symétrique : dans une paire `[i, j]`, `i` est l'observateur
et `j` l'observé. Elles sont enfin filtrées par le cône de perception, écrit sans division
pour ne jamais diviser par zéro :
`⟨v_i, x_j − x_i⟩ ≥ cos(θ_p) · ‖v_i‖ · ‖x_j − x_i‖`, avec `x_j ≠ x_i`.

**Règles (§1.3).** Elles sont calculées sur toutes les paires à la fois. Les contributions
sont regroupées par observateur avec `np.add.at` : c'est la vectorisation demandée,
sans boucle sur les animats. Un animat sans voisin reçoit une accélération nulle.

**Intégration (§1.1).** Schéma d'Euler semi-implicite : l'accélération est plafonnée à
`a_max`, puis `v ← v + Δt·a`, ramenée entre `v_min` et `v_max`, puis `x ← x + Δt·v` avec
la **nouvelle** vitesse. Ce schéma reste stable sur un ressort (la cohésion en est un),
contrairement à l'Euler explicite qui ajoute de l'énergie à chaque pas.

**Bords (§2).** Une force de rappel douce, linéaire dans une marge près de chaque mur,
et un rebond de sécurité si un animat sort quand même du cube.

---

## Extensions

**§3.2, modèle dynamique** (`"modele": "dynamique"`). Les règles deviennent des forces :
`a = (F − γ‖v‖v) / m`. La composante normale de l'accélération (celle qui fait tourner)
est bornée par `min(‖v‖² / R_min, ω_max · ‖v‖)`, la composante tangentielle est conservée.
Avec `m = 1`, `γ = 0` et la courbure désactivée, on retrouve exactement le modèle
du tronc commun.

**§3.1, obstacles.** Répulsion du sujet dans la zone de garde, quand la distance à la
surface `d_s` vérifie `d_s < δ_obs`. Ajout personnel : on exclut aussi `d_s ≤ 0`, et un
filet de sécurité replace sur la surface un animat qui se trouverait à l'intérieur, en
réfléchissant la partie de sa vitesse qui rentre. Les obstacles s'appliquent aux proies
**et** aux prédateurs.

**§3.1, prédateurs.**
- *Fuite* : formule du sujet, isotrope (sans angle mort), dans le rayon `r_danger`,
  avec `α_fuite ≫ α_ev`.
- *Chasse* : chaque prédateur choisit la proie **la plus proche dans son cône de perception**
  (cible unique, pour éviter l'effet de confusion), puis la **poursuit directement**.
- *Capture* : une cible à moins de `r_capture` de son prédateur est **retirée** de la simulation.

Les prédateurs ont leurs propres bornes (`a_pred_max`, `v_pred_min`, `v_pred_max`) et
réutilisent les fonctions `force_bords`, `pas_euler` et `rebond`. Ils sont initialisés avec
la graine + 1, sinon ils naîtraient exactement sur les premières proies.

**§4.1, interface graphique.** Fenêtre PyQt6 intégrant la scène 3D et un panneau de curseurs
(voir « Application avec panneau de contrôle »).

---

## Résultats observés

**Réglage des paramètres** (150 animats, un seul paramètre modifié à chaque fois,
ordre du groupe vers le pas 500) :

| Configuration | Ordre | Observation |
|---|---|---|
| défaut | 0,2 | plusieurs petits groupes dispersés |
| α_al = 0,15 | 0,5 | tous dans la même direction, mais répartis dans le cube |
| α_ev = 0,05 | 0,65 | un seul groupe serré |
| α_co = 0,03 | 0,60 | un groupe soudé, avec un « meneur » |
| v_min = 1 | 0,40 | beaucoup de rebonds, peu de cohésion |

Explications principales :
- la distance préférée entre deux animats vaut `d* = √(α_ev / α_co)` ;
  diminuer α_ev ou augmenter α_co donne le même `d* ≈ 2,2` au lieu de 3,9 ;
- le « meneur » n'est programmé nulle part : il émerge de l'angle mort du cône de
  perception (l'animat de tête ne voit personne devant lui) ;
- le rayon de virage minimal vaut `R = v² / a_max` : à vitesse double, il est multiplié par 4.

Avec `r_p = 10`, des bancs séparés de plus de 10 unités ne se voient pas et ne se
rejoignent jamais. Avec `r_p = 15`, on obtient un seul banc (ordre de 0,96 à 0,99 selon la
graine). Ce réglage est celui de `2_banc.json`.

**Obstacle** (`5_obstacle.json`, nombre maximal de proies dans la sphère sur 1000 pas) :

| Étape | Maximum |
|---|---|
| sans force d'obstacle | 59 |
| force d'obstacle, `v_min = 1`, `a_max = 0,2` | 22 |
| `v_min = 0,3`, `a_max = 0,5` | 0 |

Une proie qui arrive de face reçoit une répulsion exactement opposée à sa vitesse : elle la
freine sans la faire tourner, et `v_min` l'empêche de ralentir. Il faut pouvoir freiner ou
tourner plus vite pour contourner l'obstacle.

Même constat pour les prédateurs (`8_complet.json`, graine 42, 2000 pas) : sans gestion des
obstacles, un prédateur est dans une sphère pendant 57 pas ; avec la force seule, 19 pas
(la chasse le pousse vers sa cible et `a_pred_max` plafonne la répulsion) ; avec la force
et le filet de sécurité, 0.

**Prédateurs** (`6_predateurs.json` et `7_predateurs_sans_fuite.json`, 2 prédateurs,
150 proies, 1000 pas, moyenne sur 3 graines) :

| | Proies restantes |
|---|---|
| avec fuite | 137 / 150 |
| sans fuite | 99 / 150 |

La fuite divise par environ 4 le nombre de captures.

---

## Limites et pistes

- Les rebonds sur les murs sont fréquents : la force de rappel est trop faible pour
  faire tourner un banc rapide dans la marge (`R = v² / a = 1 / 0,05 = 20` pour une marge de 5).
- Les vitesses restent souvent à `v_min` : l'alignement fait la moyenne de vecteurs qui ne
  sont pas alignés, ce qui raccourcit les vitesses, et rien ne pousse les animats vers l'avant.
  Une force de propulsion constante `f` donnerait une vraie vitesse de croisière
  `v* = √(f / γ)` dans le modèle dynamique.
- Les prédateurs utilisent toujours le modèle cinématique, même quand les proies sont en
  modèle dynamique.
- Options du sujet non implémentées : poursuite par interception, effet de panique,
  fatigue du prédateur (annexe A).

---

## Déclaration d'usage de l'IA

Ce projet a été réalisé avec l'aide de Claude (Anthropic) : 

- **Écrit par l'IA à ma demande :** `animats/visualisation.py` (affichage) et
  `animats/application.py` (interface PyQt6), les fonctions `sortir_obstacle`
  (`extensions/obstacles.py`) et `capturer` (`extensions/predateurs.py`), ainsi que les
  tests marqués « Test généré par IA ».
- **Inspiré par l'IA :** les passages signalés en commentaire dans le code.
- **Écrit par moi :** le reste du code (initialisation, voisinage, règles, intégration, bords,
  configuration, export, modèle dynamique, force d'obstacle, fuite, choix des cibles, chasse,
  pas des prédateurs), corrigé au fil des revues.

Chaque portion générée est signalée en commentaire dans le code.