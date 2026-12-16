# Animats 3D — simulation de bancs et de vols coordonnés

Simulation en Python de groupes d'animaux artificiels (« animats » ou « boids ») en 3D.
Chaque animat suit des règles **purement locales** (évitement, alignement, cohésion) et
un comportement de groupe **émerge** : banc de poissons, vol d'oiseaux.

Le projet couvre le **tronc commun** du sujet et deux **extensions** :
- §3.2 : modèle dynamique (forces, masse, traînée, rayon de courbure minimal) ;
- §3.1 : obstacles sphériques, prédateurs (fuite des proies, chasse, capture).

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

### Affichage 3D interactif

```
python -m animats.visualisation                          # paramètres par défaut
python -m animats.visualisation configs/banc.json        # paramètres d'un fichier
```

| Commande | Effet |
|---|---|
| Espace | pause / reprise |
| R | recommencer la simulation |
| T | mode « animat témoin » : l'animat 0 en orange, ses voisins perçus en jaune |
| Clic gauche + glisser | tourner autour du cube |
| Molette | zoomer |
| Maj + glisser | déplacer le point de vue |
| Échap | fermer |

Le titre de la fenêtre affiche le numéro du pas, l'**ordre du groupe**
(1 = tous dans la même direction, environ 0 = désordre) et, avec des prédateurs,
le nombre de proies restantes et de captures.

### Export vidéo

```
python -m animats.export configs/predateurs.json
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

---

## Configurations fournies (`configs/`)

Un fichier JSON n'a besoin de contenir que les paramètres qui changent : les autres
prennent leur valeur par défaut (`PARAMS_DEFAUT` dans `animats/config.py`).
Une clé inconnue (faute de frappe) provoque une erreur explicite.

| Fichier | Ce qu'il montre |
|---|---|
| `defaut.json` | paramètres par défaut : petits groupes dispersés |
| `alignement_fort.json`, `evitement_faible.json`, `cohesion_forte.json`, `vitesse_min.json` | expériences : un seul paramètre modifié à chaque fois |
| `banc.json` | réglage final : un seul banc compact et aligné |
| `dynamique.json` | extension §3.2 : masse, traînée, virages limités |
| `obstacle.json` | extension §3.1 : le banc contourne une sphère |
| `predateurs.json` | extension §3.1 : deux prédateurs chassent le banc |
| `predateurs_sans_fuite.json` | idem, mais les proies ne fuient pas (comparaison) |

---

## Organisation du code

```
animats/                 tronc commun
├── config.py            paramètres par défaut, lecture et écriture JSON
├── initialisation.py    positions et vitesses initiales
├── voisinage.py         recherche des voisins : KDTree + cône de perception
├── regles.py            évitement, alignement, cohésion
├── integration.py       schéma d'Euler semi-implicite + bornes vmin, vmax, amax
├── bords.py             force de rappel près des murs + rebond de sécurité
├── simulation.py        un pas de simulation complet (pas_simulation)
├── visualisation.py     affichage 3D interactif (vispy)
└── export.py            export vidéo MP4 + JSON
extensions/
├── dynamique.py         §3.2 : forces, traînée, contrainte de courbure
├── obstacles.py         §3.1 : répulsion des obstacles + filet de sécurité
└── predateurs.py        §3.1 : fuite, choix de cible, chasse, capture
```

L'état est stocké dans des tableaux NumPy de forme `(n, 3)` : positions `X` et
vitesses `V` des proies, positions `P` et vitesses `W` des prédateurs.

---

## Modèle (tronc commun)

**Voisinage (§1.2).** Un `cKDTree` trouve les paires d'animats à distance au plus `r_perception`,
en O(N log N) au lieu de O(N²). Les paires sont ensuite orientées dans les deux sens
(la perception n'est pas symétrique), puis filtrées par le cône de perception, sans
division, pour ne jamais diviser par zéro :
`⟨v_i, x_j − x_i⟩ ≥ cos(θ_p) · ‖v_i‖ · ‖x_j − x_i‖`, avec `x_j ≠ x_i`.

**Règles (§1.3).** Elles sont calculées sur toutes les paires à la fois, et les contributions
sont regroupées par observateur avec `np.add.at` (vectorisation, sans boucle sur les animats).
Un animat sans voisin reçoit une accélération nulle.

**Intégration (§1.1).** Schéma d'Euler semi-implicite : `a` est plafonnée à `a_max`, puis
`v ← v + Δt·a`, ramenée entre `v_min` et `v_max`, puis `x ← x + Δt·v` avec la **nouvelle**
vitesse. Ce schéma reste stable sur un ressort, contrairement à l'Euler explicite.

**Bords (§2).** Une force de rappel douce, linéaire dans une marge près de chaque mur,
et un rebond de sécurité si un animat sort quand même du cube.

---

## Extensions

**§3.2, modèle dynamique** (`"modele": "dynamique"`). Les règles deviennent des forces :
`a = (F − γ‖v‖v) / m`. La composante normale de l'accélération est bornée par
`min(‖v‖² / R_min, ω_max · ‖v‖)`. Avec `m = 1` et `γ = 0` (et la courbure désactivée),
on retrouve exactement le modèle du tronc commun.

**§3.1, obstacles.** Répulsion du sujet dans la zone de garde `0 < d_s < δ_obs`
(`d_s` = distance à la surface). Ajout personnel : un filet de sécurité qui replace
sur la surface un animat qui se trouverait à l'intérieur, et réfléchit sa vitesse.

**§3.1, prédateurs.**
- *Fuite* : formule du sujet, isotrope, dans le rayon `r_danger`, avec `alpha_fuite ≫ alpha_ev`.
- *Chasse* : chaque prédateur choisit la proie **la plus proche dans son cône** (cible unique,
  pour éviter l'effet de confusion), puis la **poursuit directement**.
- *Capture* : une cible à moins de `r_capture` de son prédateur est **retirée** de la simulation.

---

## Résultats observés

**Réglage des paramètres** (150 animats, ordre du groupe vers le pas 500) :

| Configuration | Ordre | Observation |
|---|---|---|
| défaut | 0,2 | plusieurs petits groupes dispersés |
| alignement fort | 0,5 | tous dans la même direction, mais répartis dans le cube |
| évitement faible | 0,65 | un seul groupe serré |
| cohésion forte | 0,60 | un groupe soudé, avec un « meneur » |
| vitesse min à 1 | 0,40 | beaucoup de rebonds, peu de cohésion |

Explications principales :
- la distance préférée entre deux animats vaut `d* = √(α_ev / α_co)` ;
  évitement faible et cohésion forte donnent le même `d* ≈ 2,2` au lieu de 3,9 ;
- le « meneur » n'est programmé nulle part : il émerge de l'angle mort du cône de
  perception (l'animat de tête ne voit personne devant lui) ;
- le rayon de virage minimal vaut `R = v² / a_max` : à vitesse double, il est multiplié par 4.

Avec `r_perception = 10`, plusieurs bancs séparés de plus de 10 unités ne se voient pas
et ne se rejoignent jamais. Avec `r_perception = 15`, on obtient un seul banc
(ordre 0,96 à 0,99 selon la graine).

**Obstacle** (nombre maximal d'animats à l'intérieur de la sphère sur 1000 pas) :

| Étape | Maximum |
|---|---|
| sans force d'obstacle | 59 |
| force d'obstacle, `v_min = 1`, `a_max = 0,2` | 22 |
| `v_min = 0,3`, `a_max = 0,5` | 0 |

Un animat qui arrive de face reçoit une répulsion purement opposée à sa vitesse : elle le
freine sans le faire tourner, et `v_min` l'empêche de ralentir. Il faut pouvoir freiner
ou tourner plus vite pour contourner l'obstacle.

**Prédateurs** (`predateurs.json`, 2 prédateurs, 150 proies, 1000 pas, 3 graines) :

| | Proies restantes (moyenne) |
|---|---|
| avec fuite | 137 / 150 |
| sans fuite | 99 / 150 |

La fuite divise par environ 4 le nombre de captures.

---

## Limites et pistes

- Les rebonds sur les murs sont fréquents : la force de rappel est trop faible pour
  faire tourner un banc rapide dans la marge (`R = v² / a = 20` pour une marge de 5).
- Les prédateurs ne tiennent pas compte des obstacles.
- Les vitesses restent souvent à `v_min` : rien ne pousse les animats vers l'avant.
  Une force de propulsion constante donnerait une vraie vitesse de croisière
  `v* = √(f / γ)` dans le modèle dynamique.
- Options du sujet non implémentées : poursuite par interception, effet de panique,
  fatigue du prédateur (annexe A).

---

## Déclaration d'usage de l'IA

Ce projet a été réalisé avec l'aide de Claude (Anthropic), utilisé comme tuteur :
explication du sujet, proposition d'architecture, revue et correction de mon code étape par étape.

- **Écrit par l'IA à ma demande :** `animats/visualisation.py` (affichage), les fonctions
  `sortir_obstacle` (`extensions/obstacles.py`) et `capturer` (`extensions/predateurs.py`),
  ainsi que les tests marqués « Test généré par IA ».
- **Inspiré par l'IA :** les passages signalés en commentaire dans le code.
- **Écrit par moi :** le reste du code (initialisation, voisinage, règles, intégration, bords,
  configuration, export, modèle dynamique, force d'obstacle, fuite, choix des cibles,
  chasse, pas des prédateurs), corrigé au fil des revues.

Chaque portion générée est signalée en commentaire dans le code.