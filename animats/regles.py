import numpy as np

from animats.voisinage import vecteur_relatif

# Logique inspirée par IA pour la fonction d'évitement

def evitement(X,paires,alpha_ev) :


    a_ev = np.zeros_like(X,dtype=float)
    d = vecteur_relatif(X,paires)
    norm_d = np.linalg.norm(d,axis=1)
    contribution = d / (norm_d[:,np.newaxis]**2)
    np.add.at(a_ev,paires[:,0],contribution) # permet d'additionner plusieurs animats à éviter
    return -alpha_ev * a_ev # retourne une matrice de shape (n,3)

def nombre_voisins(paires,n) :
    return np.bincount(paires[:,0],minlength=n) # retourne le nombre de voisin par animat shape (n,) à la position de l'observateur

def moyenne_voisins(A,paires_totaux) :

    a_moy = np.zeros_like(A, dtype=float)
    aj = A[paires_totaux[:, 1]]  # on récupère l'animat observé
    nb_voisin = nombre_voisins(paires_totaux, len(A)) # retourne le nombre de voisins par animat
    poids = (1 / nb_voisin[paires_totaux[:, 0]])  # on divise par le nombre de voisins de chaque animat observateur
    contribution = poids[:, np.newaxis] * aj # contribution de chaque voisin, pondérée par 1 / nombre de voisins de l'observateur
    np.add.at(a_moy, paires_totaux[:, 0], contribution) # on place cette moyenne a la position de l'animat observateur
    return a_moy,nb_voisin # on retourne a_moy de shape (n,3) et nb_voisin de shape (n,)

def alignement(V,paires_totaux,alpha_al) :

    v_moy,nb_voisin = moyenne_voisins(V,paires_totaux) # vitesse moyenne des voisins de chaque animat
    acceleration_al = alpha_al * (v_moy - V) # on applique la formule
    acceleration_al[nb_voisin == 0] = 0 # les animat n'ayant pas de voisin on met le vecteur d'accélération pour l'alignement à 0 pour éviter de les faire freiner
    return acceleration_al # on retourne la matrice contenant l'acceleration d'alignement de chaque animat de shape (n,3)

def cohesion(X,paires_totaux,alpha_co) :
    x_moy, nb_voisin = moyenne_voisins(X,paires_totaux)  # barycentre des voisins de chaque animat
    acceleration_co = alpha_co * (x_moy - X) # on applique la formule
    acceleration_co[nb_voisin == 0] = 0 # les animats n'ayant pas de voisin on met le vecteur d'accélération pour la cohésion à 0 pour éviter de les faire freiner
    return acceleration_co # on retourne la matrice contenant l'accélération de cohésion de chaque animat de shape (n,3)

def calculer_accelerations(X, V, paires, alpha_ev, alpha_al, alpha_co):
    ev = evitement(X,paires,alpha_ev)
    al = alignement(V,paires,alpha_al)
    co = cohesion(X,paires,alpha_co)
    return ev + al + co # on retourne la somme des accélérations de shape (n,3)



