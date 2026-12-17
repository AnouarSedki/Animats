from pathlib import Path
import imageio
from animats.visualisation import Visualisation
from animats.config import sauvegarder_config,charger_config,PARAMS_DEFAUT
import sys

# Logique inspirée par IA mais écrite par moi-même

def exporter_video(p,chemin_video,nb_pas,fps=30) :

    Path(chemin_video).parent.mkdir(exist_ok=True, parents=True) # créer le dossier dans lequel la vidéo sera mis
    fenetre = Visualisation(p) # on initialise la fênetre de visualisation
    fenetre.minuterie.stop() # on arrête la minuterie

    with imageio.get_writer(chemin_video, fps=fps) as video :
        for k in range(nb_pas) :
            fenetre.avancer() # on fait avancer le visualisation
            image = fenetre.canvas.render() # on récupère l'image
            video.append_data(image) # on l'ajoute à la vidéo

    sauvegarder_config(p,Path(chemin_video).with_suffix(".json"))


if __name__ == "__main__":

    if len(sys.argv)>1 :
        p = charger_config(sys.argv[1])

    else  :
        p = PARAMS_DEFAUT

    exporter_video(p,"sorties/simu_3d.mp4",1000)






