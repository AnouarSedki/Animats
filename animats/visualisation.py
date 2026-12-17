"""
Affichage 3D interactif de la simulation, avec vispy (sujet §2).

Ce que l'on voit :
    - le cube [0, L]^3 en gris ;
    - chaque proie comme un point vert-bleu, avec un petit segment dans la
      direction de sa vitesse (orientation) ;
    - chaque prédateur comme un point rouge plus gros, avec son segment ;
    - les obstacles comme des sphères violettes semi-transparentes.

Commandes clavier (la fenêtre doit avoir le focus) :
    Espace : pause / reprise
    R      : réinitialiser la simulation
    T      : mode « animat témoin » : la proie 0 en orange foncé et ses voisins
             perçus en jaune (débogage du voisinage, suggéré par le sujet §2)
    Échap  : fermer la fenêtre
Souris : clic gauche + glisser pour tourner, molette pour zoomer,
         Maj + glisser pour déplacer le point de vue.

Lancement, depuis la racine du projet :
    python -m animats.visualisation                       (paramètres par défaut)
    python -m animats.visualisation configs/banc.json     (paramètres d'un fichier)

[Déclaration d'usage IA] Ce fichier a été écrit par Claude (assistant IA) à ma
demande : il concerne l'affichage (outil), pas le cœur du calcul. Je l'ai relu
et je sais expliquer chaque partie. Le calcul de la simulation (pas_simulation
et les modules qu'il appelle) est mon propre code.
"""

import sys

import numpy as np
from vispy import app, scene
from vispy.visuals.transforms import STTransform

from animats.config import PARAMS_DEFAUT, charger_config
from animats.initialisation import initialiser_simulation
from animats.simulation import pas_simulation
from animats.voisinage import calculer_voisinage
from extensions.predateurs import initialiser_predateur

# Couleurs au format RGBA, valeurs entre 0 et 1.
COULEUR_ANIMAT = (0.11, 0.62, 0.46, 1.0)      # vert-bleu
COULEUR_TEMOIN = (0.85, 0.35, 0.19, 1.0)      # orange foncé
COULEUR_VOISIN = (0.94, 0.62, 0.15, 1.0)      # jaune-orangé
COULEUR_PREDATEUR = (0.80, 0.10, 0.12, 1.0)   # rouge
COULEUR_CUBE = (0.55, 0.55, 0.55, 1.0)        # gris
COULEUR_OBSTACLE = (0.55, 0.45, 0.85, 0.35)   # violet semi-transparent


# ----------------------------------------------------------------------
# Fonctions de géométrie (pures, testables sans fenêtre)
# ----------------------------------------------------------------------
def aretes_cube(taille_boite):
    """Renvoie les 12 arêtes du cube [0, L]^3 sous forme d'un tableau (24, 3).

    Chaque arête est donnée par ses deux extrémités, à la suite : les lignes 0
    et 1 forment la première arête, les lignes 2 et 3 la deuxième, etc. C'est
    le format attendu par vispy avec connect="segments".
    """
    L = taille_boite
    # Les 8 coins : toutes les combinaisons de 0 et L sur x, y et z.
    coins = np.array([[x, y, z] for x in (0, L) for y in (0, L) for z in (0, L)], dtype=float)
    # Deux coins sont reliés par une arête s'ils diffèrent sur exactement UNE coordonnée.
    aretes = [
        (i, j)
        for i in range(8)
        for j in range(i + 1, 8)
        if np.count_nonzero(coins[i] != coins[j]) == 1
    ]
    return coins[np.array(aretes).ravel()]


def segments_orientation(X, V, longueur):
    """Renvoie un segment par individu, de x à x + longueur · v / ‖v‖ : tableau (2n, 3).

    Les segments ont tous la même longueur : ils montrent la DIRECTION de la
    vitesse, pas sa norme. Pas de division par zéro : ‖v‖ ≥ v_min > 0.
    """
    directions = V / np.linalg.norm(V, axis=1)[:, np.newaxis]   # (n, 3), vecteurs unitaires
    extremites = np.empty((2 * len(X), 3))
    extremites[0::2] = X                                         # lignes paires : départ
    extremites[1::2] = X + longueur * directions                 # lignes impaires : arrivée
    return extremites


def ordre_du_groupe(V):
    """Norme de la moyenne des directions : 1 si tous vont dans le même sens, ≈ 0 si désordre.

    Renvoie 0 s'il n'y a plus aucune proie (toutes capturées).
    """
    if len(V) == 0:
        return 0.0
    directions = V / np.linalg.norm(V, axis=1)[:, np.newaxis]
    return np.linalg.norm(directions.mean(axis=0))


# ----------------------------------------------------------------------
# Fenêtre interactive
# ----------------------------------------------------------------------
class Visualisation:
    """Fenêtre vispy qui fait avancer la simulation et la redessine en continu.

    La classe garde l'état entre deux images : proies (X, V), prédateurs (P, W),
    le numéro du pas, le nombre total de captures et la pause.
    """

    def __init__(self, p, montrer=True):
        # montrer=False : la scène n'ouvre pas sa propre fenêtre ; elle est intégrée
        # dans une autre (l'application PyQt6, animats/application.py).
        self.p = p
        L = p["taille_boite"]
        self.en_pause = False
        self.mode_temoin = False

        # La fenêtre (dimensions multiples de 16 pour l'export vidéo) et la zone 3D.
        self.canvas = scene.SceneCanvas(
            keys="interactive", show=montrer, bgcolor="white", size=(1024, 768)
        )
        self.view = self.canvas.central_widget.add_view()

        # Caméra qui tourne autour du centre du cube.
        self.view.camera = scene.cameras.TurntableCamera(
            fov=45, distance=3 * L, elevation=25, azimuth=40
        )
        self.view.camera.center = (L / 2, L / 2, L / 2)

        # Le cube : dessiné une seule fois, il ne bouge pas.
        scene.visuals.Line(
            pos=aretes_cube(L), connect="segments", color=COULEUR_CUBE, parent=self.view.scene
        )

        # Les obstacles : une sphère semi-transparente par obstacle, dessinée une seule fois.
        # vispy crée la sphère en (0, 0, 0) ; STTransform la déplace au centre de l'obstacle.
        for obstacle in p["obstacles"]:
            sphere = scene.visuals.Sphere(
                radius=obstacle["rayon"], method="latitude",
                color=COULEUR_OBSTACLE, shading="smooth", parent=self.view.scene,
            )
            sphere.transform = STTransform(translate=obstacle["centre"])

        # Proies et prédateurs : segments d'orientation et points, mis à jour à chaque pas.
        self.segments = scene.visuals.Line(
            connect="segments", color=COULEUR_ANIMAT, parent=self.view.scene
        )
        self.points = scene.visuals.Markers(parent=self.view.scene)
        self.segments_pred = scene.visuals.Line(
            connect="segments", color=COULEUR_PREDATEUR, width=2, parent=self.view.scene
        )
        self.points_pred = scene.visuals.Markers(parent=self.view.scene)

        self.reinitialiser()

        # Clavier, et minuterie qui appelle self.avancer environ 60 fois par seconde.
        self.canvas.events.key_press.connect(self.touche)
        self.minuterie = app.Timer(interval=1 / 60, connect=self.avancer, start=True)

    def reinitialiser(self):
        p = self.p
        self.X, self.V = initialiser_simulation(
            p["graine"], p["nb_animats"], p["taille_boite"], p["v0"]
        )
        self.P, self.W = initialiser_predateur(p)
        self.pas = 0
        self.captures = 0
        self.redessiner()

    def avancer(self, event=None):
        """Appelé par la minuterie : un pas de simulation, puis on redessine."""
        if self.en_pause:
            return
        self.X, self.V, self.P, self.W, nb = pas_simulation(self.X, self.V, self.P, self.W, self.p)
        self.captures += nb
        self.pas += 1
        self.redessiner()

    def redessiner(self):
        n = len(self.X)
        L = self.p["taille_boite"]

        # --- Proies ---
        couleurs = np.tile(COULEUR_ANIMAT, (n, 1))   # (n, 4) : une couleur par proie
        tailles = np.full(n, 7.0)                     # (n,)   : une taille par proie, en pixels

        if self.mode_temoin and n > 0:
            cos_theta_p = np.cos(np.radians(self.p["theta_p_deg"]))
            paires = calculer_voisinage(self.X, self.V, self.p["r_perception"], cos_theta_p)
            voisins_du_temoin = paires[paires[:, 0] == 0, 1]   # les j tels que [0, j] est une paire
            couleurs[voisins_du_temoin] = COULEUR_VOISIN
            couleurs[0] = COULEUR_TEMOIN
            tailles[voisins_du_temoin] = 11.0
            tailles[0] = 14.0

        if n > 0:
            self.points.visible = True
            self.segments.visible = True
            self.points.set_data(self.X, face_color=couleurs, edge_width=0, size=tailles)
            self.segments.set_data(pos=segments_orientation(self.X, self.V, 0.06 * L))
        else:
            # Toutes les proies ont été capturées : on n'affiche plus rien pour elles.
            self.points.visible = False
            self.segments.visible = False

        # --- Prédateurs ---
        if len(self.P) > 0:
            self.points_pred.visible = True
            self.segments_pred.visible = True
            self.points_pred.set_data(self.P, face_color=COULEUR_PREDATEUR, edge_width=0, size=16)
            self.segments_pred.set_data(pos=segments_orientation(self.P, self.W, 0.10 * L))
        else:
            self.points_pred.visible = False
            self.segments_pred.visible = False

        # --- Titre ---
        self.canvas.title = self.texte_etat()

    def texte_etat(self):
        """Résumé de l'état courant : pas, ordre du groupe, proies restantes et captures."""
        etat = " — PAUSE" if self.en_pause else ""
        texte_pred = (
            f" — proies {len(self.X)}/{self.p['nb_animats']} — captures {self.captures}"
            if len(self.P) > 0 else ""
        )
        return (
            f"Animats 3D — pas {self.pas} — ordre du groupe {ordre_du_groupe(self.V):.2f}"
            f"{texte_pred}{etat}"
        )

    def touche(self, event):
        if event.text == " ":
            self.en_pause = not self.en_pause
            self.redessiner()
        elif event.text in ("r", "R"):
            self.reinitialiser()
        elif event.text in ("t", "T"):
            self.mode_temoin = not self.mode_temoin
            self.redessiner()


def lancer(p=PARAMS_DEFAUT):
    """Ouvre la fenêtre et lance la boucle d'affichage (bloque jusqu'à la fermeture)."""
    fenetre = Visualisation(p)   # garder une référence, sinon la fenêtre serait détruite
    app.run()
    return fenetre


if __name__ == "__main__":
    if len(sys.argv) > 1:
        lancer(charger_config(sys.argv[1]))
    else:
        lancer()