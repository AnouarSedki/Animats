import numpy as np

from animats.voisinage import calculer_voisinage
from animats.regles import calculer_accelerations
from animats.bords import force_bords
from animats.integration import pas_euler
from animats.bords import rebond
from animats.initialisation import initialiser_simulation
from extensions.dynamique import acceleration_dynamique,limiter_courbure

PARAMS_DEFAUT = {
    "nb_animats": 300,     "taille_boite": 50.0,  "graine": 42,
    "dt": 1.0,
    "r_perception": 10.0,  "theta_p_deg": 135.0,
    "alpha_ev": 0.15,      "alpha_al": 0.05,      "alpha_co": 0.01,
    "v0": 1.0,             "v_min": 0.5,          "v_max": 2.0,     "a_max": 0.1,
    "marge_bords": 5.0,    "alpha_bords": 0.05,
    "modele": "cinematique",   # ou dynamique
    "masse": 1.0,
    "gamma": 0.1,
    "R_min": 5.0,
    "omega_max": 0.5,
}


def pas_simulation(X,V,p) :
    voisins = calculer_voisinage(X,V,p["r_perception"],np.cos(np.radians(p["theta_p_deg"])))
    accelerations = (calculer_accelerations(X,V,voisins,p["alpha_ev"],p["alpha_al"],p["alpha_co"])
                         + force_bords(X,p["taille_boite"],p["marge_bords"],p["alpha_bords"]))

    if p["modele"] == "dynamique" :

        accelerations = acceleration_dynamique(accelerations,V,p["masse"],p["gamma"])
        accelerations = limiter_courbure(accelerations,V,p["R_min"],p["omega_max"])

    X_pas,V_pas = pas_euler(X,V,accelerations,p["dt"],p["a_max"],p["v_min"],p["v_max"])
    X_new, V_new = rebond(X_pas,V_pas,p["taille_boite"])
    return X_new, V_new




# Test généré par IA

if __name__ == "__main__":

    X, V = initialiser_simulation(PARAMS_DEFAUT["graine"], PARAMS_DEFAUT["nb_animats"],
                                  PARAMS_DEFAUT["taille_boite"], PARAMS_DEFAUT["v0"])

    for k in range(500):
        X, V = pas_simulation(X, V, PARAMS_DEFAUT)

    normes = np.linalg.norm(V, axis=1)
    print(X.min() >= 0, X.max() <= 50)  # True True : personne n'est sorti
    print(normes.min() >= 0.5 - 1e-9, normes.max() <= 2 + 1e-9)  # True True : vitesses bornées
    print(np.isfinite(X).all())  # True : aucun nan
    cos_theta_p = np.cos(np.radians(PARAMS_DEFAUT["theta_p_deg"]))
    print(len(calculer_voisinage(X, V, PARAMS_DEFAUT["r_perception"], cos_theta_p)))  # doit être > 0