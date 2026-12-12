import numpy as np

from animats.voisinage import vecteur_relatif

# Logique inspiré par IA pour la fonction d'évitement

def evitement(X,paires,alpha_ev) :

    a_ev = np.zeros_like(X,dtype=float)
    d = vecteur_relatif(X,paires)
    norm_d = (np.linalg.norm(d,axis=1))**2
    contribution = d / (norm_d[:,np.newaxis])
    np.add.at(a_ev,paires[:,0],contribution)
    return -alpha_ev * a_ev

def nombre_voisins(paires,n) :
    return np.bincount(paires[:,0],minlength=n) # retourne le nombre de voisin par animats shape (n,) à la position de l'observateur

def moyenne_voisins(A,paires_totaux) :

    a_moy = np.zeros_like(A, dtype=float)
    aj = A[paires_totaux[:, 1]]
    nb_voisin = nombre_voisins(paires_totaux, len(A))
    poids = (1 / nb_voisin[paires_totaux[:, 0]])
    contribution = poids[:, np.newaxis] * aj
    np.add.at(a_moy, paires_totaux[:, 0], contribution)
    return a_moy,nb_voisin

def alignement(V,paires_totaux,alpha_al) :

    v_moy,nb_voisin = moyenne_voisins(V,paires_totaux)
    acceleration_vit = alpha_al * (v_moy - V)
    acceleration_vit[nb_voisin == 0] = 0
    return acceleration_vit

def cohesion(X,paires_totaux,alpha_co) :
    x_moy, nb_voisin = moyenne_voisins(X,paires_totaux)
    acceleration_vit = alpha_co * (x_moy - X)
    acceleration_vit[nb_voisin == 0] = 0
    return acceleration_vit

def calculer_accelerations(X, V, paires, alpha_ev, alpha_al, alpha_co):
    ev = evitement(X,paires,alpha_ev)
    al = alignement(V,paires,alpha_al)
    co = cohesion(X,paires,alpha_co)
    return ev + al + co


    ...