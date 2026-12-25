# Réflexions par étape : à écrire toi-même (150–200 mots chacune)

La consigne note comment **ta** pensée a changé (8 pts). Voici seulement des faits vérifiables de HW6 et des questions.
Les heures sont celles de Taïwan. « Message » = ce que tu as écrit toi-même dans la session Claude de HW6.

## 1. Task
- Message du 1/12, 13:34 : un ami a eu un F1_TEXT de 1 « assez facilement ». Ton score était de 0,92 ; il est passé à 1,0 avec sub31.
- À toi : qu'est-ce que tu croyais que F1_TEXT mesurait ? Qu'est-ce que tu as compris ensuite ?

## 2. Data
- 200 des 696 images IR de test sont en pseudo-couleur, aucune dans le train. Validation découpée en sous-séquences.
- À toi : quand as-tu su que le test ne ressemblait pas au train ? Qu'est-ce que tu regarderais en premier la prochaine fois ?

## 3. Modeling
- Messages du 29/11, 16:06 et du 1/12, 13:42 : de la grosse R&D sur les hotspots avant l'affinage.
- Résultats : auto-entraînement 0,515 → 0,597 ; synthétique, données externes et multi-vues : aucun gain.
- À toi : est-ce que tu ferais encore « grosse R&D d'abord » ?

## 4. Submission
- Message du 1/12, 14:04 : hotspot et F1_TEXT n'ont rien à voir, donc on peut les tester en même temps.
- Le 2/12, 00:29 : sub35 refusé par la plateforme. sub35b (même contenu, réencodé) a ensuite eu un score (0,8909).
- À toi : comment as-tu choisi le dernier envoi (profondeur 1575) ?

## 5. Review
- Message du 16/12, 13:48 : améliorer le modèle sans trop coller au test public, par peur de l'overfit. Public 65e, privé 22e.
- À toi : est-ce que le résultat prouve ton idée, ou est-ce que la chance a joué ?

## Logs de Stage 2
- L'AI TA n'a pas été utilisé pendant la compétition : son premier log date du 14/12 et les soumissions ont fermé le 4/12.
- Ta vraie session Claude de la compétition (21/11 au 4/12) existe :
  `~/.claude/projects/-home-arnaud-Documents-NCU-CE6102-Homework-HW6/67e74692-2776-498c-b0a8-eeb2955e79d3.jsonl`.
  Relis-la avant de la rendre : elle peut contenir des infos personnelles.
