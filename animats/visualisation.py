
"""
Affichage 3D interactif de la simulation, avec vispy (sujet §2).

Ce que l'on voit :
    - le cube [0, L]^3 en gris ;
    - chaque animat comme un point ;
    - son orientation comme un petit segment dans la direction de sa vitesse.

Commandes clavier (la fenêtre doit avoir le focus) :
    Espace : pause / reprise
    R      : réinitialiser la simulation
    T      : mode « animat témoin » : l'animat 0 en orange foncé et ses voisins
             perçus en jaune (débogage du voisinage, suggéré par le sujet §2)
    Échap  : fermer la fenêtre
Souris : clic gauche + glisser pour tourner, molette pour zoomer,
         Maj + glisser pour déplacer le point de vue.

Lancement, depuis la racine du projet :
    python -m animats.visualisation

[Déclaration d'usage IA] Ce fichier a été écrit par Claude (assistant IA) à ma
demande : il concerne l'affichage (outil), pas le cœur du calcul. Je l'ai relu
et je sais expliquer chaque partie. Le calcul de la simulation (pas_simulation
et les modules qu'il appelle) est mon propre code.
"""

import numpy as np
from vispy import app, scene
import sys

from vispy.visuals.transforms import STTransform
from animats.config import PARAMS_DEFAUT, charger_config
from animats.initialisation import initialiser_simulation
from animats.simulation import  pas_simulation
from animats.voisinage import calculer_voisinage

# Couleurs au format RGBA, valeurs entre 0 et 1.
COULEUR_ANIMAT = (0.11, 0.62, 0.46, 1.0)   # vert-bleu
COULEUR_TEMOIN = (0.85, 0.35, 0.19, 1.0)   # orange foncé
COULEUR_VOISIN = (0.94, 0.62, 0.15, 1.0)   # jaune-orangé
COULEUR_CUBE = (0.55, 0.55, 0.55, 1.0)     # gris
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
    """Renvoie un segment par animat, de x à x + longueur · v / ‖v‖ : tableau (2n, 3).

    Les segments ont tous la même longueur : ils montrent la DIRECTION de la
    vitesse, pas sa norme. Pas de division par zéro : ‖v‖ ≥ v_min > 0.
    """
    directions = V / np.linalg.norm(V, axis=1)[:, np.newaxis]   # (n, 3), vecteurs unitaires
    extremites = np.empty((2 * len(X), 3))
    extremites[0::2] = X                                         # lignes paires : départ
    extremites[1::2] = X + longueur * directions                 # lignes impaires : arrivée
    return extremites


def ordre_du_groupe(V):
    """Norme de la moyenne des directions : 1 si tous vont dans le même sens, ≈ 0 si désordre."""
    directions = V / np.linalg.norm(V, axis=1)[:, np.newaxis]
    return np.linalg.norm(directions.mean(axis=0))


# ----------------------------------------------------------------------
# Fenêtre interactive
# ----------------------------------------------------------------------
class Visualisation:
    """Fenêtre vispy qui fait avancer la simulation et la redessine en continu.

    La classe garde l'état entre deux images : X, V, le numéro du pas, la pause.
    """

    def __init__(self, p):
        self.p = p
        L = p["taille_boite"]
        self.en_pause = False
        self.mode_temoin = False

        # La fenêtre et la zone 3D.
        self.canvas = scene.SceneCanvas(
            keys="interactive", show=True, bgcolor="white", size=(1000, 750)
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
        for obstacle in p["obstacles"]:
            sphere = scene.visuals.Sphere(
                radius=obstacle["rayon"], method="latitude",
                color=COULEUR_OBSTACLE, shading="smooth", parent=self.view.scene,
            )
            sphere.transform = STTransform(translate=obstacle["centre"])


        # Les segments d'orientation et les points : mis à jour à chaque pas.
        self.segments = scene.visuals.Line(
            connect="segments", color=COULEUR_ANIMAT, parent=self.view.scene
        )
        self.points = scene.visuals.Markers(parent=self.view.scene)

        self.reinitialiser()

        # Clavier, et minuterie qui appelle self.avancer environ 60 fois par seconde.
        self.canvas.events.key_press.connect(self.touche)
        self.minuterie = app.Timer(interval=1 / 60, connect=self.avancer, start=True)

    def reinitialiser(self):
        p = self.p
        self.X, self.V = initialiser_simulation(
            p["graine"], p["nb_animats"], p["taille_boite"], p["v0"]
        )
        self.pas = 0
        self.redessiner()

    def avancer(self, event=None):
        """Appelé par la minuterie : un pas de simulation, puis on redessine."""
        if self.en_pause:
            return
        self.X, self.V = pas_simulation(self.X, self.V, self.p)
        self.pas += 1
        self.redessiner()

    def redessiner(self):
        n = len(self.X)
        couleurs = np.tile(COULEUR_ANIMAT, (n, 1))   # (n, 4) : une couleur par animat
        tailles = np.full(n, 7.0)                     # (n,)   : une taille par animat, en pixels

        if self.mode_temoin:
            cos_theta_p = np.cos(np.radians(self.p["theta_p_deg"]))
            paires = calculer_voisinage(self.X, self.V, self.p["r_perception"], cos_theta_p)
            voisins_du_temoin = paires[paires[:, 0] == 0, 1]   # les j tels que [0, j] est une paire
            couleurs[voisins_du_temoin] = COULEUR_VOISIN
            couleurs[0] = COULEUR_TEMOIN
            tailles[voisins_du_temoin] = 11.0
            tailles[0] = 14.0

        self.points.set_data(self.X, face_color=couleurs, edge_width=0, size=tailles)
        longueur = 0.06 * self.p["taille_boite"]
        self.segments.set_data(pos=segments_orientation(self.X, self.V, longueur))

        etat = " — PAUSE" if self.en_pause else ""
        self.canvas.title = (
            f"Animats 3D — pas {self.pas} — ordre du groupe {ordre_du_groupe(self.V):.2f}{etat}"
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

    if len(sys.argv) > 1 :
        params = charger_config(sys.argv[1])
        lancer(params)

    else :
        lancer()