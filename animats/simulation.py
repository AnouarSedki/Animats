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

def pas_simulation(X,V,p) :
    voisins = calculer_voisinage(X,V,p["r_perception"],np.cos(np.radians(p["theta_p_deg"])))
    accelerations = (calculer_accelerations(X,V,voisins,p["alpha_ev"],p["alpha_al"],p["alpha_co"])
                         + force_bords(X,p["taille_boite"],p["marge_bords"],p["alpha_bords"]))

    if p["modele"] == "dynamique" :

        accelerations = acceleration_dynamique(accelerations,V,p["masse"],p["gamma"])
        accelerations = limiter_courbure(accelerations,V,p["R_min"],p["omega_max"])

    for obstacle in p["obstacles"] :
        centre = np.array(obstacle["centre"])
        accelerations = accelerations + force_obstacle(X,centre,obstacle["rayon"],p["alpha_obs"],p["delta_obs"])


    X_pas,V_pas = pas_euler(X,V,accelerations,p["dt"],p["a_max"],p["v_min"],p["v_max"])
    X_new, V_new = rebond(X_pas,V_pas,p["taille_boite"])

    for obstacle in p["obstacles"]: # Proposé par Claude
        X_new, V_new = sortir_obstacle(X_new, V_new, np.array(obstacle["centre"]), obstacle["rayon"])

    return X_new, V_new




# Test généré par IA

if __name__ == "__main__":
    p = charger_config("configs/obstacle.json")
    X, V = initialiser_simulation(p["graine"], p["nb_animats"], p["taille_boite"], p["v0"])

    centre = np.array([25.0, 25.0, 25.0])
    nb_dedans_max = 0
    for k in range(1000):
        X, V = pas_simulation(X, V, p)
        dedans = np.linalg.norm(X - centre, axis=1) < 8.0
        nb_dedans_max = max(nb_dedans_max, dedans.sum())

    print("Nombre maximal d'animats dans l'obstacle :", nb_dedans_max)