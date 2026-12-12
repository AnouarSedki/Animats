import numpy as np

from voisinage import vecteur_relatif

# Logique inspiré par IA pour la fonction d'évitement

def evitement(X,paires,alpha_ev) :

    a_ev = np.zeros_like(X,dtype=float)
    d = vecteur_relatif(X,paires)
    norm_d = (np.linalg.norm(d,axis=1))**2
    contribution = d / (norm_d[:,np.newaxis])
    np.add.at(a_ev,paires[:,0],contribution)
    return -alpha_ev * a_ev

def voisins_totaux() :
    return 0

def alignement(V,paires_totaux,alpha_vit) :
    return 0

def cohesion() :
    return 0