# Révisions

Quiz de révision en espagnol, en maths, en physique-chimie et en SVT, avec la correction expliquée après chaque question.

Le site est statique : il n'y a rien à compiler. GitHub Pages sert directement les fichiers de la branche `main`.

## Organisation

```
index.html                 page unique du site
assets/app.js              affichage des matières, des thèmes et des quiz
assets/style.css           mise en forme
quiz/catalogue.json        liste des matières, des thèmes et des fiches d'exercices
quiz/<matière>/<thème>.json   les questions d'un quiz
exercices/<matière>/          fiches d'exercices corrigés (PDF) et leurs scripts
```

Les adresses du site suivent la même logique :

- `#/` : choix de la matière
- `#/physique-chimie` : choix du thème, puis les fiches d'exercices de la matière
- `#/physique-chimie/dosages-spectres-ir` : le quiz (ce lien peut être partagé tel quel)

## Ajouter un quiz

1. Créer le fichier des questions, par exemple `quiz/maths/suites.json` :

```json
{
  "titre": "Suites numériques",
  "niveau": "Terminale, spécialité maths",
  "questions": [
    {
      "categorie": "Suites géométriques",
      "question": "Texte de la question",
      "reponses": ["La bonne réponse", "Une mauvaise", "Une autre", "Encore une autre"],
      "explication": "Pourquoi la bonne réponse est juste.",
      "indice": "Un coup de pouce, facultatif."
    }
  ]
}
```

2. Déclarer le quiz dans `quiz/catalogue.json`, dans la liste `themes` de sa matière :

```json
{
  "id": "suites",
  "titre": "Suites numériques",
  "niveau": "Terminale spécialité",
  "description": "Une phrase qui résume le contenu.",
  "questions": 20,
  "fichier": "quiz/maths/suites.json"
}
```

Règles à respecter :

- **La première réponse de `reponses` est toujours la bonne.** Les réponses sont mélangées à l'affichage.
- `id` ne contient que des minuscules, des chiffres et des tirets : il sert d'adresse.
- `categorie` et `indice` sont facultatifs. Avec au moins deux catégories, le résultat final détaille le score par catégorie.
- Les textes des questions, réponses, indices et explications acceptent du HTML simple, par exemple `H<sub>2</sub>O` ou `10<sup>−3</sup>`.

### Quiz tiré au hasard

Un quiz peut contenir une grande réserve de questions dont chaque partie ne pose qu'un petit nombre, tiré au hasard. Il suffit d'ajouter `tirage` au fichier du quiz, avec le nombre de questions à tirer dans chaque catégorie :

```json
"tirage": { "Verbes réguliers": 4, "Radical irrégulier": 5 },
```

Chaque question peut aussi avoir un `groupe` (par exemple le verbe concerné) : une partie ne pose jamais deux questions du même groupe tant qu'il en reste d'autres dans la catégorie. Les questions tirées sont mélangées, et « Nouvelle série » refait un tirage. Dans le catalogue, `questions` vaut alors le total de `tirage`.

Le quiz `quiz/espagnol/preterito-indefinido.json` est produit par le script Python du même nom : modifier le script, puis le relancer.

Pour ajouter une matière, ajouter une entrée dans `matieres` avec un `id`, un `titre` et une liste `themes`.

## Fiches d'exercices

Chaque fiche PDF du dossier `exercices/` est produite par le script Python du même nom, qui contient les énoncés et les corrigés. Pour la refaire après une modification, lancer la commande indiquée en tête du script, par exemple :

```
uv run --with reportlab --with matplotlib python exercices/maths/probabilites-loi-binomiale-serie-1.py
```

Une fiche apparaît dans la section « Exercices » de la page de sa matière quand elle est déclarée dans `quiz/catalogue.json`, dans la liste `exercices` de cette matière :

```json
"exercices": [
  {
    "titre": "Probabilités, espérance, variance et loi binomiale : série 1",
    "niveau": "Terminale spécialité",
    "description": "Les cinq exercices de la série.",
    "fichier": "exercices/maths/probabilites-loi-binomiale-serie-1.pdf"
  }
]
```

## Tester sur son ordinateur

Le site charge ses fichiers JSON par le réseau : ouvrir `index.html` d'un double-clic ne suffit pas. Lancer un petit serveur depuis le dossier du projet :

```
python3 -m http.server 8000
```

puis ouvrir <http://localhost:8000>.

## Meilleur score

Le meilleur score de chaque quiz est gardé dans le navigateur de la personne qui joue (stockage local). Rien n'est envoyé ni partagé.
