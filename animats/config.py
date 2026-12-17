import json

PARAMS_DEFAUT = {

    "nb_animats": 300,          # nombre d'animats
    "taille_boite": 50.0,       # taille du cube
    "graine": 42,               # seed de départ pour l'aléatoire
    "dt": 1.0,                  # pas de temps

    "r_perception": 10.0,       # rayon du cône de perception
    "theta_p_deg": 135.0,       # demi-angle θ_p en degrés

    "alpha_ev": 0.15,           # coefficient d'évitement
    "alpha_al": 0.05,           # coefficient d'alignement
    "alpha_co": 0.01,           # coefficient de cohésion
    "v0": 1.0,                  # vitesse de départ
    "v_min": 0.5,               # vitesse minimum
    "v_max": 2.0,               # vitesse maximum
    "a_max": 0.1,               # accélération maximum

    "marge_bords": 5.0,         # épaisseur de la zone près des murs où la force de rappel agit
    "alpha_bords": 0.05,        # coefficient de repoussement au bords

    "modele": "cinematique",    # ou dynamique
    "masse": 1.0,               # masse de l'animats
    "gamma": 0.1,               # coefficient de frottement
    "R_min": 5.0,               # rayon de courbure minimal
    "omega_max": 0.5,           # vitesse angulaire maximale


    "obstacles": [],            # liste d'obstacles
    "alpha_obs": 1.0,           # coefficient de repoussement de l'obstacle
    "delta_obs": 5.0,           # épaisseur de la zone de garde autour de l'obstacle


    "nb_predateurs": 0,          # nombre de prédateurs
    "v_pred": 1.0,               # vitesse initiale des prédateurs
    "v_pred_min": 0.5,           # vitesse minimale des prédateurs
    "v_pred_max": 1.6,           # vitesse maximum des prédateurs plus rapides que les proies en croisière, moins qu'une proie qui fuit (v_max = 2)
    "a_pred_max": 0.3,           # accélération maximum
    "r_pred": 20.0,              # rayon du cône de perception du prédateur
    "theta_pred_deg": 60.0,      # demi-angle θ_p en degrés des prédateurs
    "alpha_chasse": 0.3,         # coefficient de chasse
    "alpha_fuite": 1.0,          # coefficient de fuite  > au coefficient d'évitement
    "r_danger": 10.0,            # rayon de détection du danger
    "r_capture": 1.0,            # distance de capture d'un animat
}

def sauvegarder_config(p,chemin) :       # permet de sauvegarder la configuration utilisée
    with open(chemin, "w", encoding="utf-8") as f :
        json.dump(p, f, indent=4, ensure_ascii=False)

def charger_config(chemin) : # permet de chargerune configuration donnée
    with open(chemin, "r", encoding="utf-8") as f:
        p = json.load(f)
    inconnues =  set(p) - set(PARAMS_DEFAUT)

    if len(inconnues) > 0 :
        raise ValueError(f"Paramètres inconnus : {inconnues}")
    params = PARAMS_DEFAUT.copy()
    params.update(p)
    return params


if __name__ == "__main__":

    # 1. Aller-retour : sauvegarder puis recharger doit redonner le même dictionnaire
    sauvegarder_config(PARAMS_DEFAUT, "configs/defaut.json")
    print(charger_config("configs/defaut.json") == PARAMS_DEFAUT)  # True

    # 2. Fichier partiel : les clés absentes prennent la valeur par défaut
    with open("configs/test_partiel.json", "w", encoding="utf-8") as f:
        f.write('{"alpha_al": 0.15}')
    p = charger_config("configs/test_partiel.json")
    print(p["alpha_al"], p["alpha_ev"])  # 0.15  0.15  (alpha_al modifié, alpha_ev par défaut)

