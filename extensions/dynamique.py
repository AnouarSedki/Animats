import numpy as np


def acceleration_dynamique(F,V,masse,gamma) :

    return (1 / masse) * (F - gamma * np.linalg.norm(V,axis=1)[:,np.newaxis] * V ) # dynamique newtonienne

def limiter_courbure(a,V,R_min,omega_max) :

    norm_V = np.linalg.norm(V,axis=1)
    composante_tang = (np.sum(a * V,axis=1) / (norm_V)**2)[:,np.newaxis] * V
    composante_normale = a - composante_tang

    limite = np.minimum((norm_V**2/R_min),(omega_max * norm_V)) # condition de la borne

    norm_cn = np.linalg.norm(composante_normale,axis=1)
    masque = norm_cn > limite
    facteur = limite[masque] / norm_cn[masque]
    composante_normale[masque] = composante_normale[masque] * facteur[:,np.newaxis]

    return composante_tang + composante_normale

