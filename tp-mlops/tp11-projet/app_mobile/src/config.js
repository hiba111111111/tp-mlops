// Adresse et cle de l'API : le seul fichier qui change selon l'endroit ou tourne l'application.
// (sur ce poste l'API ecoute sur le port 8001 : le port 8000 est pris par un autre projet)
//   navigateur du poste (npm run web) : http://localhost:8001
//   emulateur Android                 : http://10.0.2.2:8001
//   telephone sur le meme wifi        : http://10.22.57.98:8001
export const API = { url: 'http://localhost:8001', cle: 'cle-app-mobile-tp11' };
