from scipy.spatial import cKDTree
import numpy as np

# [i, j], i est l'observateur et j l'observé

def paires_candidates(X,r_perception) : # la complexité O(N log N)
    return cKDTree(X).query_pairs(r=r_perception,output_type='ndarray') # renvoie un tableau de paires voisins shape : (p,2)

def paires_orientees(paires) :
    return np.vstack((paires,np.fliplr(paires))) # renvoie un tableau de paires voisins orientées dans les deux sens shape : (2p,2)

def vecteur_relatif(X,paires):
    return X[paires[:,1]] - X[paires[:,0]] # vecteur x_j - x_i de l'observateur i vers l'observé j, shape (q, 3) shape : (2p,3)

def filtrer_cone(X,V,paires,cos_theta_p) :
    '''
    # renvoie les paires passant la condition du cosinus de similarité shape : (m,2) avec  m <= 2p
    '''
    d = vecteur_relatif(X,paires)
    v = V[paires[:,0]]
    produit_scalaire = np.sum(v*d,axis=1)
    norm_v = np.linalg.norm(v, axis=1)
    norm_d = np.linalg.norm(d, axis=1)
    return paires[( norm_d> 0) & (produit_scalaire >= cos_theta_p * norm_v * norm_d)]  # On change la condition pour éviter une division par 0 dans le cas où deux animats auraient la même position

def calculer_voisinage(X,V,r_perception,cos_theta_p):
    paires_c = paires_candidates(X,r_perception)
    paires_o = paires_orientees(paires_c)
    return filtrer_cone(X,V,paires_o,cos_theta_p)

if __name__  == "__main__" :

    X = np.array([[0., 0., 0.],  # animat 0
                  [1., 0., 0.],  # animat 1 : à distance 1 de l'animat 0
                  [5., 0., 0.]])  # animat 2 : à distance 4 de l'animat 1, 5 de l'animat 0

    Y = paires_candidates(X, 5.0)
    Y_oriente = paires_orientees(Y)

    print(Y_oriente)
    print(vecteur_relatif(X,Y_oriente))

    # Test fait par IA

    V2 = np.array([[1., 0., 0.], [1., 0., 0.]])

    # 1. Asymétrie : 0 voit 1, mais 1 ne voit pas 0
    X2 = np.array([[0., 0., 0.], [1., 0., 0.]])
    print(calculer_voisinage(X2, V2, 2.0, np.cos(np.radians(135))))  # [[0 1]]

    # 2. Voisin sur le côté à 120° : doit être vu avec θp = 135°
    X3 = np.array([[0., 0., 0.], [-0.5, 0.866, 0.]])
    print(calculer_voisinage(X3, V2, 2.0, np.cos(np.radians(135))))  # doit contenir [[0 1][1 0]]

    # 3. Deux animats au même endroit : tableau vide, sans RuntimeWarning
    X4 = np.array([[0., 0., 0.], [0., 0., 0.]])
    print(calculer_voisinage(X4, V2, 2.0, -1.0))  # []