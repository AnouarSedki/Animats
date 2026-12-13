import json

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
    "obstacles": [],
    "alpha_obs": 1.0,
    "delta_obs": 5.0,
}

def sauvegarder_config(p,chemin) :
    with open(chemin, "w", encoding="utf-8") as f :
        json.dump(p, f, indent=4, ensure_ascii=False)

def charger_config(chemin) :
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

    # 3. Faute de frappe : doit lever une ValueError qui cite "alpha_eve"
    with open("configs/test_faute.json", "w", encoding="utf-8") as f:
        f.write('{"alpha_eve": 1.0}')
    charger_config("configs/test_faute.json")  # → ValueError