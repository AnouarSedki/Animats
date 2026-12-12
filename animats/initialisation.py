import numpy as np

# Vecteurs positions initiaux définis dans [0,L[ dans le cube

def positions_initiales(rng,n,taille_boite):
    return rng.uniform(0,taille_boite,(n,3))

# Vecteurs directions initiaux de norme 1 pointant vers un point de la sphère

def directions_initiales(rng,n) :
    X = rng.normal(0,1,(n,3))
    norm =  np.linalg.norm(X,axis=1)
    return X / norm[:,np.newaxis] # ajout d'une dimension pour effectuer la division par la norme

# Vecteurs vitesses initiaux mis à l'échelle autour de v0

def vitesses_initiales(rng,n,v0) :
    return directions_initiales(rng,n) * v0

# Initialisation complète de la simulation

def initialiser_simulation(graine,n,taille_boite,v0) :
    rng = np.random.default_rng(graine)
    X = positions_initiales(rng,n,taille_boite)
    V = vitesses_initiales(rng,n,v0)
    return X,V

if __name__ == "__main__" :

    rng = np.random.default_rng(42)
    graine = 42
    n = 1000
    taille_boite = 50
    v0 = 5

    print(positions_initiales(rng, n, taille_boite).shape) # (1000,3)
    print(directions_initiales(rng, n).shape) # (1000,3)

    # On teste si les vitesses sont bien mises à l'échelle autour de v0

    V = vitesses_initiales(rng,n,v0)
    print(np.allclose(np.linalg.norm(V,axis=1),5)) # True

    X,V = initialiser_simulation(graine,n,taille_boite,v0)
    print(X.shape,V.shape) # X : (1000,3) ; V :(1000,3)

    # Tester la reproductibilité

    X, V = initialiser_simulation(42, 1000, 50, 5)
    X2, V2 = initialiser_simulation(42, 1000, 50, 5)
    print(np.array_equal(X, X2), np.array_equal(V, V2))  # True True