# Sécurité

Une IA qui agit sur ton PC peut faire des dégâts, surtout un petit modèle qui peut mal comprendre.
Sésame limite les risques ainsi.

## Niveaux de risque

Chaque outil déclare un niveau :

- **libre** : exécuté directement (ouvrir, lire, volume, infos, météo…).
- **confirmer** : Sésame affiche l'action exacte avec ses arguments et attend ton **oui**.
  Concerné notamment : supprimer, déplacer, ranger un dossier, fermer une appli,
  éteindre / redémarrer / veille, PowerShell, envoyer un message, rejoindre un vocal,
  cliquer sur un bouton sensible (envoyer, supprimer, payer…), oublier une info.

Les confirmations se désactivent avec `confirmations = false` dans `config.toml`. **Déconseillé.**

## Garde-fous

- **Suppression vers la corbeille** uniquement (`send2trash`), jamais de suppression définitive.
- **Extinction / redémarrage différés de 30 s**, annulables (« annule l'extinction »).
- **Messages** : pour Discord, le titre de la conversation ouverte est vérifié avant l'envoi ;
  les e-mails ne sont que des brouillons, c'est toi qui cliques sur Envoyer.
- **Journal** : chaque action (outil, arguments, résultat, statut ok / refusé / erreur) est écrite
  dans `sesame/logs/actions.log` (JSON, une ligne par action).
- **Si tu refuses** une action, l'IA en est informée et ne doit pas la refaire.

## Limites

- Sésame **n'est pas un bac à sable** : un outil `libre` s'exécute avec tes droits utilisateur.
- L'outil PowerShell peut tout faire : garde les confirmations activées et lis la commande avant de valider.
- Le pilotage d'interface (clics, saisie clavier) agit sur la fenêtre au premier plan : évite d'utiliser
  le PC pendant qu'il s'exécute.
- Laisse Ollama sur `localhost` ; ne l'expose pas sur le réseau.

## Signaler une faille

Utilise l'onglet *Security* du dépôt GitHub (« Report a vulnerability ») plutôt qu'une issue publique.
