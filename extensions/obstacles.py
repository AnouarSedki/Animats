import numpy as np

def force_obstacle(X,centre,rayon,alpha_obs,delta_obs):
    A =  np.zeros_like(X,dtype=float)
    d =  X - centre
    dist = np.linalg.norm(d,axis=1)
    ds = dist - rayon
    masque  = ((0 < ds) & (ds < delta_obs))
    intensite = alpha_obs * (1 / ds[masque] - 1 / delta_obs)  # (k,)
    direction = d[masque] / dist[masque][:,np.newaxis]  # (k, 3)
    A[masque] = intensite[:, np.newaxis] * direction # on définit la force de repoussement de l'obstacle
    return A


def sortir_obstacle(X, V, centre, rayon):
    """Filet de sécurité : ramène sur la surface d'un obstacle sphérique les animats
    qui se trouvent à l'intérieur, et réfléchit la partie de leur vitesse qui rentre.

    [Déclaration d'usage IA] Fonction écrite par Claude (assistant IA).
    Ce cas n'est pas traité par le sujet (§3.1) : c'est un ajout de robustesse,
    sur le même principe que le rebond sur les murs.

    Entrées : X, V de forme (n, 3) ; centre de forme (3,) ; rayon (nombre).
    Sortie  : X_nouveau, V_nouveau, deux NOUVEAUX tableaux (n, 3).
    """
    X_nouveau = X.copy()
    V_nouveau = V.copy()

    d = X - centre                              # (n, 3)  du centre vers chaque animat
    dist = np.linalg.norm(d, axis=1)            # (n,)    distance au centre
    # Animats à l'intérieur. On exclut dist == 0 (animat pile au centre) :
    # la normale n'y est pas définie (cas extrêmement improbable).
    masque = (dist < rayon) & (dist > 0)        # (n,)

    n_vec = d[masque] / dist[masque][:, np.newaxis]     # (k, 3)  normale unitaire sortante

    # 1. Ramener les animats sur la surface : x = c + R · n
    X_nouveau[masque] = centre + rayon * n_vec

    # 2. Réfléchir la vitesse seulement si elle rentre dans l'obstacle (⟨v, n⟩ < 0) :
    #    v ← v − 2 ⟨v, n⟩ n. np.minimum(·, 0) vaut 0 pour les animats qui sortent déjà.
    prod_scal = np.sum(V_nouveau[masque] * n_vec, axis=1)        # (k,)
    V_nouveau[masque] -= 2 * np.minimum(prod_scal, 0)[:, np.newaxis] * n_vec

    return X_nouveau, V_nouveau