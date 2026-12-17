"""
Application PyQt6 : pilotage de la simulation en temps réel (extension optionnelle §4.1).

Une fenêtre unique contient :
    - à gauche, la scène 3D (la même que animats/visualisation.py) ;
    - à droite, un panneau de contrôle avec des curseurs pour modifier pendant la
      simulation alpha_ev, alpha_al, alpha_co, r_p et theta_p (exigés par le sujet),
      ainsi que alpha_fuite (utile quand il y a des prédateurs) ;
    - les boutons Lecture/Pause et Réinitialiser (exigés par le sujet), le mode
      « animat témoin », le chargement et l'enregistrement d'une configuration JSON.

Principe : les curseurs modifient directement le dictionnaire de paramètres p.
Comme pas_simulation relit p à chaque pas, le changement agit immédiatement,
sans redémarrer la simulation.

Lancement, depuis la racine du projet :
    python -m animats.application                      (paramètres par défaut)
    python -m animats.application configs/2_banc.json  (paramètres d'un fichier)

[Déclaration d'usage IA] Ce fichier a été écrit par Claude (assistant IA) à ma
demande : il concerne l'interface (extension optionnelle), pas le cœur du calcul.
Je l'ai relu et je sais expliquer chaque partie.
"""

import json
import math
import sys

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)
from vispy import app as vispy_app

from animats.config import PARAMS_DEFAUT, charger_config, sauvegarder_config
from animats.visualisation import Visualisation

# Curseurs du panneau : (clé dans p, libellé, minimum, maximum, pas, nombre de décimales)
CURSEURS_REGLES = [
    ("alpha_ev", "Évitement α_ev", 0.0, 0.5, 0.01, 2),
    ("alpha_al", "Alignement α_al", 0.0, 0.5, 0.01, 2),
    ("alpha_co", "Cohésion α_co", 0.0, 0.1, 0.001, 3),
    ("r_perception", "Rayon de perception r_p", 1.0, 30.0, 0.5, 1),
    ("theta_p_deg", "Demi-angle θ_p (degrés)", 10.0, 180.0, 5.0, 0),
]
CURSEURS_PREDATEURS = [
    ("alpha_fuite", "Fuite α_fuite", 0.0, 3.0, 0.1, 1),
]


class Curseur(QWidget):
    """Un curseur pour un paramètre décimal.

    Un QSlider ne manipule que des entiers : on lui donne les numéros des crans
    0, 1, 2, ... et on convertit : valeur = minimum + numéro × pas.
    """

    def __init__(self, cle, libelle, vmin, vmax, pas, decimales, valeur, quand_change):
        super().__init__()
        self.cle = cle
        self.vmin = vmin
        self.pas = pas
        self.decimales = decimales
        self.quand_change = quand_change

        self.titre = QLabel(libelle)
        self.affichage = QLabel()
        self.affichage.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.affichage.setMinimumWidth(50)

        self.curseur = QSlider(Qt.Orientation.Horizontal)
        self.curseur.setRange(0, round((vmax - vmin) / pas))   # nombre de crans

        ligne = QHBoxLayout()
        ligne.addWidget(self.titre)
        ligne.addWidget(self.affichage)
        colonne = QVBoxLayout(self)
        colonne.setContentsMargins(0, 4, 0, 4)
        colonne.addLayout(ligne)
        colonne.addWidget(self.curseur)

        self.regler(valeur)
        self.curseur.valueChanged.connect(self.cran_change)

    def regler(self, valeur):
        """Place le curseur sur une valeur, sans prévenir la fenêtre (pas de boucle)."""
        self.curseur.blockSignals(True)
        self.curseur.setValue(round((valeur - self.vmin) / self.pas))
        self.curseur.blockSignals(False)
        self.afficher(valeur)

    def afficher(self, valeur):
        self.affichage.setText(f"{valeur:.{self.decimales}f}")

    def cran_change(self, cran):
        # round(..., 6) évite des valeurs comme 0.15000000000000002 dans le JSON enregistré.
        valeur = round(self.vmin + cran * self.pas, 6)
        self.afficher(valeur)
        self.quand_change(self.cle, valeur)


class FenetrePrincipale(QMainWindow):
    """Fenêtre de l'application : scène 3D à gauche, panneau de contrôle à droite."""

    def __init__(self, p):
        super().__init__()
        self.p = p
        self.vue = None
        self.setWindowTitle("Animats 3D — panneau de contrôle")

        # --- Mise en page : zone 3D | panneau ---
        centre = QWidget()
        disposition = QHBoxLayout(centre)
        self.zone_3d = QVBoxLayout()
        disposition.addLayout(self.zone_3d, stretch=1)
        panneau = QWidget()
        panneau.setFixedWidth(330)
        disposition.addWidget(panneau)
        self.setCentralWidget(centre)
        colonne = QVBoxLayout(panneau)

        # --- Curseurs des règles et de la perception ---
        groupe_regles = QGroupBox("Règles et perception")
        colonne_regles = QVBoxLayout(groupe_regles)
        self.curseurs = []
        for reglage in CURSEURS_REGLES:
            curseur = Curseur(*reglage, valeur=p[reglage[0]], quand_change=self.changer_parametre)
            self.curseurs.append(curseur)
            colonne_regles.addWidget(curseur)
        self.etiquette_d_etoile = QLabel()
        self.etiquette_d_etoile.setWordWrap(True)
        colonne_regles.addWidget(self.etiquette_d_etoile)
        colonne.addWidget(groupe_regles)

        # --- Curseurs des prédateurs ---
        groupe_pred = QGroupBox("Prédateurs (si présents)")
        colonne_pred = QVBoxLayout(groupe_pred)
        for reglage in CURSEURS_PREDATEURS:
            curseur = Curseur(*reglage, valeur=p[reglage[0]], quand_change=self.changer_parametre)
            self.curseurs.append(curseur)
            colonne_pred.addWidget(curseur)
        colonne.addWidget(groupe_pred)

        # --- Boutons de contrôle ---
        groupe_controle = QGroupBox("Contrôle")
        colonne_controle = QVBoxLayout(groupe_controle)
        self.bouton_pause = QPushButton("Pause")
        self.bouton_pause.clicked.connect(self.basculer_pause)
        bouton_reinit = QPushButton("Réinitialiser")
        bouton_reinit.clicked.connect(self.reinitialiser)
        self.case_temoin = QCheckBox("Animat témoin et ses voisins")
        self.case_temoin.toggled.connect(self.basculer_temoin)
        ligne_boutons = QHBoxLayout()
        ligne_boutons.addWidget(self.bouton_pause)
        ligne_boutons.addWidget(bouton_reinit)
        colonne_controle.addLayout(ligne_boutons)
        colonne_controle.addWidget(self.case_temoin)
        colonne.addWidget(groupe_controle)

        # --- Configuration JSON ---
        groupe_config = QGroupBox("Configuration")
        colonne_config = QVBoxLayout(groupe_config)
        bouton_charger = QPushButton("Charger un fichier JSON…")
        bouton_charger.clicked.connect(self.charger)
        bouton_enregistrer = QPushButton("Enregistrer les paramètres…")
        bouton_enregistrer.clicked.connect(self.enregistrer)
        colonne_config.addWidget(bouton_charger)
        colonne_config.addWidget(bouton_enregistrer)
        colonne.addWidget(groupe_config)

        # --- État de la simulation ---
        groupe_etat = QGroupBox("État")
        colonne_etat = QVBoxLayout(groupe_etat)
        self.etiquette_etat = QLabel()
        self.etiquette_etat.setWordWrap(True)
        colonne_etat.addWidget(self.etiquette_etat)
        colonne.addWidget(groupe_etat)
        colonne.addStretch()

        self.creer_vue()
        self.mettre_a_jour_d_etoile()

        # Rafraîchit le panneau « État » 5 fois par seconde (suffisant pour la lecture).
        self.minuterie_etat = QTimer(self)
        self.minuterie_etat.timeout.connect(self.mettre_a_jour_etat)
        self.minuterie_etat.start(200)

    # ------------------------------------------------------------------
    # Scène 3D
    # ------------------------------------------------------------------
    def creer_vue(self):
        """(Re)crée la scène 3D intégrée. Nécessaire au chargement d'un fichier,
        car les obstacles ne sont dessinés qu'une fois, à la création de la scène."""
        if self.vue is not None:
            self.vue.minuterie.stop()
            self.zone_3d.removeWidget(self.vue.canvas.native)
            self.vue.canvas.close()
        self.vue = Visualisation(self.p, montrer=False)
        # canvas.native est le widget Qt qui contient la scène vispy.
        self.zone_3d.addWidget(self.vue.canvas.native)
        self.vue.mode_temoin = self.case_temoin.isChecked()
        self.bouton_pause.setText("Pause")

    # ------------------------------------------------------------------
    # Réactions aux commandes
    # ------------------------------------------------------------------
    def changer_parametre(self, cle, valeur):
        # self.p est le même dictionnaire que self.vue.p : pas_simulation lira la
        # nouvelle valeur dès le pas suivant.
        self.p[cle] = valeur
        self.mettre_a_jour_d_etoile()
        if self.vue.en_pause:
            self.vue.redessiner()   # met à jour le mode témoin même en pause

    def basculer_pause(self):
        self.vue.en_pause = not self.vue.en_pause
        self.bouton_pause.setText("Lecture" if self.vue.en_pause else "Pause")
        self.vue.redessiner()

    def reinitialiser(self):
        self.vue.reinitialiser()

    def basculer_temoin(self, coche):
        self.vue.mode_temoin = coche
        self.vue.redessiner()

    def charger(self):
        chemin, _ = QFileDialog.getOpenFileName(
            self, "Charger une configuration", "configs", "Fichiers JSON (*.json)"
        )
        if not chemin:
            return   # l'utilisateur a annulé
        try:
            p = charger_config(chemin)
        except (OSError, ValueError, json.JSONDecodeError) as erreur:
            QMessageBox.warning(self, "Configuration invalide", str(erreur))
            return
        self.p = p
        for curseur in self.curseurs:
            curseur.regler(p[curseur.cle])
        self.creer_vue()
        self.mettre_a_jour_d_etoile()

    def enregistrer(self):
        chemin, _ = QFileDialog.getSaveFileName(
            self, "Enregistrer les paramètres", "configs/mes_parametres.json",
            "Fichiers JSON (*.json)",
        )
        if chemin:
            sauvegarder_config(self.p, chemin)

    # ------------------------------------------------------------------
    # Affichages du panneau
    # ------------------------------------------------------------------
    def mettre_a_jour_d_etoile(self):
        """Distance préférée entre deux animats : d* = √(α_ev / α_co)."""
        if self.p["alpha_co"] == 0:
            texte = "Distance préférée d* : infinie (pas de cohésion)"
        else:
            d = math.sqrt(self.p["alpha_ev"] / self.p["alpha_co"])
            texte = f"Distance préférée d* = √(α_ev / α_co) = {d:.2f}"
            if d >= self.p["r_perception"]:
                texte += "  ⚠ hors du champ de perception (d* ≥ r_p)"
        self.etiquette_d_etoile.setText(texte)

    def mettre_a_jour_etat(self):
        # texte_etat() renvoie « Animats 3D — pas … — ordre … » : on passe à la ligne.
        lignes = self.vue.texte_etat().split(" — ")[1:]
        self.etiquette_etat.setText("\n".join(lignes))


def main():
    qt_app = QApplication(sys.argv)
    vispy_app.use_app("pyqt6")   # vispy utilise la même application Qt que la fenêtre
    if len(sys.argv) > 1:
        p = charger_config(sys.argv[1])
    else:
        p = PARAMS_DEFAUT.copy()   # copie : les curseurs ne doivent pas modifier PARAMS_DEFAUT
    fenetre = FenetrePrincipale(p)
    fenetre.resize(1400, 860)
    fenetre.show()
    sys.exit(qt_app.exec())


if __name__ == "__main__":
    main()