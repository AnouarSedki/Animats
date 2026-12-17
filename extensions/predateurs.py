import numpy as np
from animats.initialisation import initialiser_simulation
from animats.bords import force_bords,rebond
from animats.integration import pas_euler
from extensions.obstacles import force_obstacle, sortir_obstacle

def force_fuite(X,P,alpha_fuite,r_danger) :

    a_fuite = np.zeros_like(X,dtype=float)

    for k in range(len(P)) :                # Pour chaque prédateur on calcule l'accélération de fuite de chaque animats

        d = P[k] - X
        norm_dist = np.linalg.norm(d,axis=1)
        masque  = (norm_dist <= r_danger) & (norm_dist**2 > 0)
        contribution = (d[masque] / norm_dist[masque][:,np.newaxis]**2)
        a_fuite[masque] += contribution

    return -alpha_fuite * a_fuite

def choisir_cibles(P,W,X,r_pred,cos_theta_pred) :

    cibles = np.full(len(P), -1)

    for k in range(len(P)) : # Pour chaque prédateur

        d = X - P[k]
        norm_dist = np.linalg.norm(d,axis=1)
        prod_scal = np.sum(W[k] * d,axis=1)
        norm_vit = np.linalg.norm(W[k])
        masque = (norm_dist <= r_pred) & (norm_dist > 0) & (prod_scal >= cos_theta_pred * norm_vit * norm_dist) # on définit le cone de perception du prédateur

        if np.any(masque) : # <- condition suggérée par IA
            cibles[k] = np.argmin(np.where(masque,norm_dist,np.inf)) # on définit l'animat le plus proche  comme cible

    return cibles

def force_chasse(P, X, cibles, alpha_chasse) :

    a_chasse = np.zeros_like(P,dtype=float)

    actif  = cibles >= 0   # on filtre sur les animats et les prédateurs actifs
    x_c  = X[cibles[actif]]
    p_a = P[actif]

    d = x_c - p_a
    norm_dist = np.linalg.norm(d,axis=1)

    a_chasse[actif] = alpha_chasse * (d / norm_dist[:,np.newaxis]) # on applique l'accélération de la force de chasse pour chaque prédateur

    return a_chasse

def initialiser_predateur(p) :
    # On initialise la position et la vitesse des prédateurs
    P,W = initialiser_simulation(p["graine"]+1,p["nb_predateurs"],p["taille_boite"],p["v_pred"]) # On utilise une graine différente pour pas que les prédateurs apparaissent au même endroit que les proies

    return P,W

def pas_predateur(P,W,X,p) :

    cibles = choisir_cibles(P,W,X,p["r_pred"],np.cos(np.radians(p["theta_pred_deg"]))) # on défini une cible pour chaque prédateur
    accelerations = force_chasse(P,X,cibles,p["alpha_chasse"]) + force_bords(P,p["taille_boite"],p["marge_bords"],p["alpha_bords"]) # on calcule l'accélération

    for obstacle in p["obstacles"]: # Proposé par Claude pour éviter que les prédateurs foncent dans l'obstacle
        accelerations = accelerations + force_obstacle(P, np.array(obstacle["centre"]), obstacle["rayon"], p["alpha_obs"], p["delta_obs"])

    P_new1,W_new1 = pas_euler(P,W,accelerations,p["dt"],p["a_pred_max"],p["v_pred_min"],p["v_pred_max"]) # on applique l'intégration sur les prédateurs
    P_new, W_new = rebond(P_new1,W_new1,p["taille_boite"]) # rebond de sécurité sur les murs

    for obstacle in p["obstacles"]:# Proposé par Claude pour éviter que les prédateurs foncent dans l'obstacle
        P_new, W_new = sortir_obstacle(P_new, W_new, np.array(obstacle["centre"]), obstacle["rayon"])
    return P_new,W_new,cibles


def capturer(X, V, P, cibles, r_capture):
    """Retire les proies capturées : celles qui sont à moins de r_capture
    du prédateur qui les poursuit (sujet §3.1, option « retirée »).

    [Déclaration d'usage IA] Fonction écrite par Claude (assistant IA) à ma demande.

    Entrées : X, V (n, 3) proies ; P (M, 3) prédateurs ; cibles (M,) issues de
              choisir_cibles (-1 = pas de cible) ; r_capture (nombre).
    Sortie  : X_nouveau, V_nouveau, de forme (n - nb_captures, 3), et nb_captures.
    Coût    : O(M) pour le test de distance, O(n) pour np.delete (copie des tableaux).
    """
    actifs = cibles >= 0                      # (M,)   prédateurs qui ont une cible
    num = cibles[actifs]                      # (k,)   numéros des proies poursuivies
    d = X[num] - P[actifs]                    # (k, 3) vecteur prédateur → sa cible
    dist = np.linalg.norm(d, axis=1)          # (k,)

    # Seule la cible de chaque prédateur peut être capturée.
    # np.unique : si deux prédateurs attrapent la même proie au même pas,
    # on ne la compte (et ne la retire) qu'une seule fois.
    captures = np.unique(num[dist < r_capture])

    # On retire la même ligne dans X ET dans V, pour que chaque proie
    # garde sa propre vitesse (les deux tableaux restent alignés).
    X_nouveau = np.delete(X, captures, axis=0)
    V_nouveau = np.delete(V, captures, axis=0)

    return X_nouveau, V_nouveau, len(captures)

