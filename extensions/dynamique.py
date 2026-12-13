import numpy as np


def acceleration_dynamique(F,V,masse,gamma) :

    return (1 / masse) * (F - gamma * np.linalg.norm(V,axis=1)[:,np.newaxis] * V )

def limiter_courbure(a,V,R_min,omega_max) :

    norm_V = np.linalg.norm(V,axis=1)
    composante_tang = (np.sum(a * V,axis=1) / (norm_V)**2)[:,np.newaxis] * V
    composante_normal = a - composante_tang
    limite = np.minimum((norm_V**2/R_min),(omega_max * norm_V))
    norm_cn = np.linalg.norm(composante_normal,axis=1)
    masque = norm_cn > limite
    facteur = limite[masque] / norm_cn[masque]
    composante_normal[masque] = composante_normal[masque] * facteur[:,np.newaxis]

    return composante_tang + composante_normal

