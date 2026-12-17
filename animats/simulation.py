import numpy as np

from animats.voisinage import calculer_voisinage
from animats.regles import calculer_accelerations
from animats.bords import force_bords
from animats.integration import pas_euler
from animats.bords import rebond
from animats.initialisation import initialiser_simulation
from extensions.dynamique import acceleration_dynamique,limiter_courbure
from animats.config import PARAMS_DEFAUT, charger_config
from extensions.obstacles import force_obstacle, sortir_obstacle
from extensions.predateurs import force_fuite
from extensions.predateurs import pas_predateur,capturer,initialiser_predateur


def pas_simulation(X,V,P,W,p) : # Fonction qui calcule un pas de simulation

    # On  calcule le voisinage de chaque animats
    voisins = calculer_voisinage(X,V,p["r_perception"],np.cos(np.radians(p["theta_p_deg"])))

    # On calcule son accélération (évitement + alignement + cohésion + bords + fuite)
    accelerations = (calculer_accelerations(X,V,voisins,p["alpha_ev"],p["alpha_al"],p["alpha_co"])
                         + force_bords(X,p["taille_boite"],p["marge_bords"],p["alpha_bords"]) + force_fuite(X,P,p["alpha_fuite"],p["r_danger"]))

    # On ajoute l'accélération pour chaque obstacle
    for obstacle in p["obstacles"]:
        centre = np.array(obstacle["centre"])
        accelerations = accelerations + force_obstacle(X, centre, obstacle["rayon"], p["alpha_obs"], p["delta_obs"])

    # Pour le modèle dynamique on ajoute l'aérodynamisme et contrainte de courbure
    if p["modele"] == "dynamique" :

        accelerations = acceleration_dynamique(accelerations,V,p["masse"],p["gamma"])
        accelerations = limiter_courbure(accelerations,V,p["R_min"],p["omega_max"])

    X_pas,V_pas = pas_euler(X,V,accelerations,p["dt"],p["a_max"],p["v_min"],p["v_max"])
    X_new, V_new = rebond(X_pas,V_pas,p["taille_boite"])


    for obstacle in p["obstacles"]: # Proposé par Claude
        X_new, V_new = sortir_obstacle(X_new, V_new, np.array(obstacle["centre"]), obstacle["rayon"])

    # on calcule le pas de simulation pour les prédateurs et on définit les cibles ainsi que celles capturées
    # cela est fait en dernier car cette étape change le nombre de proies
    P_new, W_new , cibles = pas_predateur(P,W,X,p)
    X_new, V_new , nb_proie = capturer(X_new,V_new,P_new,cibles,p["r_capture"])

    return X_new, V_new , P_new , W_new , nb_proie




# Test généré par IA

if __name__ == "__main__":

    p = PARAMS_DEFAUT.copy()
    p.update({"nb_predateurs": 2, "r_perception": 15.0, "alpha_ev": 0.05,
              "alpha_al": 0.15, "alpha_co": 0.03, "v_min": 1.0, "a_max": 0.2})

    X, V = initialiser_simulation(p["graine"], p["nb_animats"], p["taille_boite"], p["v0"])
    P, W = initialiser_predateur(p)

    total = 0
    for k in range(1000):
        X, V, P, W, n = pas_simulation(X, V, P, W, p)
        total += n

    print("Proies restantes :", len(X), "/", p["nb_animats"], "— captures :", total)
    print(len(X) + total == p["nb_animats"])  # True : aucune proie perdue ni dupliquée