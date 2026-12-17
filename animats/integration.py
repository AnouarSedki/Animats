import numpy as np

def plafonner_norme(T,norme_max): # Permet de plafonner l'accélération et la vitesse si besoin
    T = T.copy()
    norm_T = np.linalg.norm(T,axis=1)
    masque = norm_T > norme_max
    T[masque] = T[masque]  * ( norme_max / norm_T[masque][:,np.newaxis])
    return T


def relever_norme(T,norme_min) : # Permet de relever la vitesse si besoin
    T = T.copy()
    norm_T = np.linalg.norm(T,axis=1)
    masque  = (norm_T < norme_min) & (norm_T > 0)
    T[masque] = T[masque]  * ( norme_min / norm_T[masque][:,np.newaxis])
    return T

def pas_euler(X,V,a,dt,a_max,v_min,v_max) : # intégration numérique du schéma d'Euler semi-implicite
    a_new = plafonner_norme(a,a_max)
    V_new = V + dt * a_new
    V_new = relever_norme(V_new,v_min)
    V_new = plafonner_norme(V_new,v_max)
    X_new = X + dt * V_new
    return X_new, V_new