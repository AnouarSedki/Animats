from pathlib import Path
import imageio
from animats.visualisation import Visualisation
from animats.config import sauvegarder_config,charger_config
import sys
from animats.simulation import PARAMS_DEFAUT
# Logique inspiré par IA mais écrite par moi-même

def exporter_video(p,chemin_video,nb_pas,fps=30) :

    Path(chemin_video).parent.mkdir(exist_ok=True, parents=True)
    fenetre = Visualisation(p)
    fenetre.minuterie.stop()

    with imageio.get_writer(chemin_video, fps=fps) as video :
        for k in range(nb_pas) :
            fenetre.avancer()
            image = fenetre.canvas.render()
            video.append_data(image)

    sauvegarder_config(p,Path(chemin_video).with_suffix(".json"))


if __name__ == "__main__":

    if len(sys.argv)>1 :
        p = charger_config(sys.argv[1])

    else  :
        p = PARAMS_DEFAUT

    exporter_video(p,"sorties/simu_3d.mp4",1000)






