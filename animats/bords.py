import numpy as np

def force_bords(X, taille_boite, marge, alpha_bords):
    A = np.zeros_like(X,dtype=float)
    masque_inf  = X < marge
    A[masque_inf] = alpha_bords * (marge-X[masque_inf]) / marge
    masque_sup  = X > taille_boite - marge
    A[masque_sup] = -alpha_bords * (X[masque_sup] - (taille_boite-marge)) / marge # on repousse l'animats
    return A

def rebond(X,V,taille_boite):
    X_nouveau = X.copy()   # on crée une copie des deux matrices
    V_nouveau = V.copy()
    masque_inf = X_nouveau < 0        # condition au bords calculé avant toute modification
    masque_sup = X_nouveau > taille_boite
    X_nouveau[masque_inf] = - X_nouveau[masque_inf] # réflexion de la position par rapport au mur : x → −x, et x → 2L − x
    X_nouveau[masque_sup] = 2 * taille_boite - X_nouveau[masque_sup]
    V_nouveau[masque_inf] = np.abs(V_nouveau[masque_inf])
    V_nouveau[masque_sup] = - np.abs(V_nouveau[masque_sup])
    return X_nouveau, V_nouveau
