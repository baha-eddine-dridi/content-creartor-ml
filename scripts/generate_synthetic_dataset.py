from __future__ import annotations

import argparse
import json
import random
import re
from pathlib import Path
from typing import Any

TOPIC_SPECS: dict[str, dict[str, Any]] = {
    "python.variables": {
        "topics": ["variables python", "affectation python", "stocker une valeur", "nommer une variable", "modifier une variable", "variables et types"],
        "tags": ["python", "variables", "affectation", "memoire", "types"],
        "definition": [
            "Une variable sert a conserver une valeur afin de la reutiliser plus tard dans le programme.",
            "En Python, une variable est un nom qui pointe vers une valeur comme un texte, un nombre ou un booleen.",
            "L'affectation associe un nom a une valeur avec le signe egal.",
        ],
        "why": ["Elle rend le code plus lisible.", "Elle evite de repeter les memes valeurs.", "Elle permet de faire evoluer un resultat pendant l'execution."],
        "code": ["nom = 'Baha'\nage = 15\nprint(nom, age)", "score = 10\nscore = score + 5\nprint(score)", "ville = 'Tunis'\nest_actif = True\nprint(ville, est_actif)"],
        "mermaid": "flowchart TD\n  A[Creer un nom] --> B[Associer une valeur]\n  B --> C[Reutiliser la variable]\n  C --> D[Modifier si necessaire]",
    },
    "python.input": {
        "topics": ["input python", "demander une saisie", "lire une entree utilisateur", "interaction terminal", "formulaire terminal"],
        "tags": ["python", "input", "terminal", "interaction", "chaine"],
        "definition": ["input() attend une reponse de l'utilisateur dans le terminal.", "La fonction input() permet de rendre un script interactif.", "input() lit toujours une valeur sous forme de texte."],
        "why": ["Elle permet d'adapter le resultat a l'utilisateur.", "Elle transforme un script fixe en petit dialogue.", "Elle sert souvent avant une conversion avec int() ou float()."],
        "code": ["nom = input('Quel est ton nom ? ')\nprint('Bonjour', nom)", "age = int(input('Age ? '))\nprint(age + 1)", "couleur = input('Couleur preferee ? ')\nprint('Tu aimes', couleur)"],
        "mermaid": "flowchart TD\n  A[Afficher la question] --> B[Attendre la saisie]\n  B --> C[Stocker la reponse]\n  C --> D[Utiliser la valeur]",
    },
    "python.print": {
        "topics": ["print python", "afficher un message", "sortie terminal", "debug avec print", "afficher une variable"],
        "tags": ["python", "print", "terminal", "affichage", "debug"],
        "definition": ["print() affiche une valeur dans le terminal.", "La fonction print() permet de montrer du texte ou le contenu d'une variable.", "print() est utile pour verifier rapidement ce qu'un programme produit."],
        "why": ["Elle aide a comprendre le resultat.", "Elle facilite les premiers tests.", "Elle sert aussi au debug simple."],
        "code": ["message = 'Bonjour Python'\nprint(message)", "x = 7\nprint('x vaut', x)", "print('Debut')\nprint('Fin')"],
        "mermaid": "flowchart TD\n  A[Preparer une valeur] --> B[Appeler print]\n  B --> C[Afficher dans le terminal]",
    },
    "python.conditions": {
        "topics": ["conditions if else", "elif python", "booleens python", "prendre une decision", "logique conditionnelle"],
        "tags": ["python", "conditions", "if", "else", "booleens"],
        "definition": ["Une condition execute un bloc seulement si un test est vrai.", "if, elif et else permettent de choisir entre plusieurs chemins.", "Une expression booleenne vaut True ou False."],
        "why": ["Elle permet au programme de reagir a une situation.", "Elle evite d'executer toutes les instructions sans distinction.", "Elle rend le code plus intelligent."],
        "code": ["age = 17\nif age >= 18:\n    print('majeur')\nelse:\n    print('mineur')", "note = 14\nif note >= 10:\n    print('reussi')", "temperature = 30\nif temperature > 25:\n    print('chaud')\nelif temperature > 15:\n    print('doux')\nelse:\n    print('froid')"],
        "mermaid": "flowchart TD\n  A[Lire une valeur] --> B{Condition vraie ?}\n  B -->|Oui| C[Bloc if]\n  B -->|Non| D[Bloc else]",
    },
    "python.loops": {
        "topics": ["boucles python", "for et while", "iteration", "repeter une action", "range python"],
        "tags": ["python", "boucles", "for", "while", "iteration"],
        "definition": ["Une boucle repete un bloc de code plusieurs fois.", "for parcourt une sequence ou une plage de valeurs.", "while repete tant qu'une condition reste vraie."],
        "why": ["Elle evite le copier-coller.", "Elle automatise les traitements repetitifs.", "Elle permet de parcourir listes, textes ou nombres."],
        "code": ["for i in range(3):\n    print(i)", "n = 0\nwhile n < 3:\n    print(n)\n    n += 1", "prenoms = ['Ali', 'Baha']\nfor prenom in prenoms:\n    print(prenom)"],
        "mermaid": "flowchart TD\n  A[Debut boucle] --> B{Encore un element ?}\n  B -->|Oui| C[Executer]\n  C --> B\n  B -->|Non| D[Fin]",
    },
    "python.functions": {
        "topics": ["fonctions python", "def return", "parametres python", "reutiliser du code", "organiser une fonction"],
        "tags": ["python", "fonctions", "def", "return", "parametres"],
        "definition": ["Une fonction regroupe des instructions reutilisables sous un nom.", "def permet de declarer une fonction.", "return renvoie un resultat a l'appelant."],
        "why": ["Elle organise le code.", "Elle evite la duplication.", "Elle facilite les tests."],
        "code": ["def saluer(nom):\n    return 'Bonjour ' + nom\nprint(saluer('Baha'))", "def addition(a, b):\n    return a + b\nprint(addition(2, 3))", "def est_pair(n):\n    return n % 2 == 0"],
        "mermaid": "flowchart TD\n  A[Definir def] --> B[Recevoir parametres]\n  B --> C[Executer]\n  C --> D[Retourner resultat]",
    },
    "web.html": {
        "topics": ["html debutant", "balises html", "structure page", "titre paragraphe", "liens html"],
        "tags": ["html", "web", "balises", "structure", "page"],
        "definition": ["HTML structure le contenu d'une page web avec des balises.", "Une page HTML contient des titres, paragraphes, liens et images.", "Les balises donnent du sens au contenu."],
        "why": ["Il aide le navigateur a comprendre la page.", "Il sert de base avant le CSS et JavaScript.", "Il rend le contenu lisible et organise."],
        "code": ["<h1>Bienvenue</h1>\n<p>Ma premiere page.</p>", "<a href='https://example.com'>Voir plus</a>", "<ul>\n  <li>HTML</li>\n  <li>CSS</li>\n</ul>"],
        "mermaid": "flowchart TD\n  A[Page HTML] --> B[Titre]\n  A --> C[Paragraphe]\n  A --> D[Lien]",
    },
    "web.css": {
        "topics": ["css debutant", "style css", "couleurs css", "layout responsive", "classes css"],
        "tags": ["css", "web", "style", "layout", "couleurs"],
        "definition": ["CSS controle l'apparence d'une page web.", "Une regle CSS cible un element puis applique des proprietes.", "CSS gere couleurs, tailles, espaces et mise en page."],
        "why": ["Il separe le contenu de la presentation.", "Il rend l'interface plus lisible.", "Il permet de reutiliser des styles."],
        "code": [".card {\n  padding: 16px;\n  background: #0f172a;\n}", "h1 {\n  color: blue;\n}", ".btn {\n  border-radius: 8px;\n  padding: 12px;\n}"],
        "mermaid": "flowchart TD\n  A[Selecteur] --> B[Proprietes]\n  B --> C[Style applique]",
    },
    "web.flexbox": {
        "topics": ["flexbox css", "display flex", "aligner avec flexbox", "justify content css", "align items css", "layout flex css"],
        "tags": ["css", "flexbox", "layout", "alignement", "responsive"],
        "definition": ["Flexbox organise les elements d'un conteneur sur un axe principal et un axe secondaire.", "display: flex transforme un conteneur en layout flexible.", "Flexbox sert a aligner, espacer et distribuer des elements dans une interface."],
        "why": ["Il simplifie l'alignement horizontal et vertical.", "Il evite les calculs manuels de tailles et marges.", "Il rend les composants plus faciles a adapter."],
        "code": [".container {\n  display: flex;\n  gap: 16px;\n  justify-content: center;\n  align-items: center;\n}", ".navbar {\n  display: flex;\n  justify-content: space-between;\n  align-items: center;\n}", ".cards {\n  display: flex;\n  flex-wrap: wrap;\n  gap: 20px;\n}"],
        "mermaid": "flowchart LR\n  A[Conteneur flex] --> B[display flex]\n  B --> C[justify-content]\n  B --> D[align-items]\n  B --> E[gap]",
    },
    "web.grid": {
        "topics": ["css grid", "display grid", "grid template columns", "grille css", "layout colonnes css"],
        "tags": ["css", "grid", "layout", "colonnes", "responsive"],
        "definition": ["CSS Grid construit une mise en page en lignes et colonnes.", "display: grid transforme un conteneur en grille.", "grid-template-columns definit la structure des colonnes."],
        "why": ["Il convient aux layouts en deux dimensions.", "Il organise facilement des cartes ou tableaux de bord.", "Il rend la structure visuelle plus predictable."],
        "code": [".gallery {\n  display: grid;\n  grid-template-columns: repeat(3, 1fr);\n  gap: 16px;\n}", ".dashboard {\n  display: grid;\n  grid-template-columns: 240px 1fr;\n}", ".cards {\n  display: grid;\n  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));\n  gap: 20px;\n}"],
        "mermaid": "flowchart TD\n  A[Conteneur grid] --> B[display grid]\n  B --> C[Colonnes]\n  B --> D[Lignes]\n  C --> E[grid-template-columns]",
    },
    "web.responsive": {
        "topics": ["responsive design css", "media query css", "adapter mobile desktop", "breakpoint css", "mobile first"],
        "tags": ["css", "responsive", "mobile", "media-query", "breakpoint"],
        "definition": ["Le responsive design adapte l'interface a la taille de l'ecran.", "Une media query applique des styles selon une condition comme la largeur.", "Mobile first consiste a concevoir d'abord l'affichage mobile."],
        "why": ["Il garde l'interface lisible sur mobile et desktop.", "Il evite les debordements et textes coupes.", "Il ameliore l'experience sur plusieurs appareils."],
        "code": [".layout {\n  display: grid;\n  grid-template-columns: 1fr 1fr;\n}\n@media (max-width: 768px) {\n  .layout { grid-template-columns: 1fr; }\n}", ".title { font-size: 32px; }\n@media (max-width: 600px) {\n  .title { font-size: 24px; }\n}", ".cards { display: flex; gap: 16px; }\n@media (max-width: 700px) {\n  .cards { flex-direction: column; }\n}"],
        "mermaid": "flowchart TD\n  A[Mobile] --> B[Styles de base]\n  B --> C{Ecran plus large ?}\n  C -->|Oui| D[Media query]\n  C -->|Non| E[Layout mobile]",
    },
    "ux.ui": {
        "topics": ["ux ui basics", "wireframe interface", "parcours utilisateur", "prototype ui", "design interface utilisateur"],
        "tags": ["ux", "ui", "design", "wireframe", "prototype"],
        "definition": ["UX/UI organise le parcours utilisateur et la presentation visuelle de l'interface.", "Un wireframe montre la structure d'un ecran avant le design final.", "Un prototype permet de tester un parcours avant le developpement."],
        "why": ["Il rend les actions importantes plus faciles a trouver.", "Il reduit la confusion utilisateur.", "Il aide a valider une idee avant de coder."],
        "code": ["Parcours: ouvrir le cours -> choisir un plan -> payer -> acceder a la lecon", "Wireframe: titre clair | action principale | contenu prioritaire | aide secondaire", "Checklist UI: contraste, hierarchie, espacement, action principale visible"],
        "mermaid": "flowchart TD\n  A[Besoin utilisateur] --> B[Parcours]\n  B --> C[Wireframe]\n  C --> D[Prototype]\n  D --> E[Test]",
    },
    "ux.accessibility": {
        "topics": ["accessibilite ui", "contraste interface", "navigation clavier", "aria labels", "a11y design"],
        "tags": ["ux", "ui", "accessibilite", "contraste", "a11y"],
        "definition": ["L'accessibilite rend une interface utilisable par plus de personnes.", "Un bon contraste rend le texte lisible.", "La navigation clavier permet d'utiliser l'interface sans souris."],
        "why": ["Elle evite d'exclure des utilisateurs.", "Elle ameliore la qualite globale du produit.", "Elle rend les interfaces plus robustes."],
        "code": ["Checklist: contraste suffisant, focus visible, labels clairs, navigation clavier", "Bouton accessible: texte clair, role correct, etat focus visible", "Formulaire accessible: label associe, message d'erreur explicite, ordre logique"],
        "mermaid": "flowchart TD\n  A[Interface] --> B[Contraste]\n  A --> C[Clavier]\n  A --> D[Labels]\n  B --> E[Utilisable par plus de personnes]\n  C --> E\n  D --> E",
    },
    "data.visualization": {
        "topics": ["visualisation donnees", "graphiques pandas", "tableau data", "explorer un dataset", "analyse visuelle"],
        "tags": ["data", "visualisation", "pandas", "graphique", "analyse"],
        "definition": ["La visualisation transforme des donnees en formes faciles a lire.", "Un graphique aide a reperer tendances et valeurs extremes.", "Un tableau resume les donnees importantes."],
        "why": ["Elle rend l'analyse plus rapide.", "Elle facilite la comparaison.", "Elle aide a expliquer les resultats."],
        "code": ["import pandas as pd\ndata = pd.DataFrame({'score': [12, 15, 18]})\nprint(data.describe())", "scores = [12, 15, 18]\nprint(max(scores))", "import pandas as pd\ndf = pd.DataFrame({'age': [14, 15]})\nprint(df.head())"],
        "mermaid": "flowchart TD\n  A[Donnees brutes] --> B[Nettoyer]\n  B --> C[Resumer]\n  C --> D[Visualiser]",
    },
}

BLOCK_SETS = [
    ["text", "codeExample", "tip"],
    ["text", "codeExample", "list", "tip"],
    ["text", "codeExample", "mermaid", "tip"],
    ["text", "table", "tip"],
    ["text", "list", "codeExample", "tip"],
    ["text", "codeExample", "table", "mermaid", "tip"],
    ["text", "quote", "codeExample", "list", "tip"],
]
LEVELS = ["beginner", "intermediate", "advanced"]
DURATIONS = [5, 7, 10, 12, 15, 20, 25]
REQUIREMENTS = [
    "expliquer simplement", "ajouter un exemple pratique", "ne pas trop detailler", "inclure une erreur frequente",
    "ajouter un mini quiz", "montrer les etapes", "faire une comparaison", "adapter pour adolescent debutant",
    "donner une astuce", "ajouter un schema", "ajouter un tableau", "proposer un exercice court",
    "expliquer le vocabulaire", "montrer un cas reel", "eviter les phrases longues",
]
OPENERS = [
    "Dans cette lecon, tu vas comprendre {topic} avec une explication progressive.",
    "L'objectif est de rendre {topic} concret avec un exemple court.",
    "Cette partie introduit {topic} puis montre comment l'utiliser en pratique.",
    "Pour apprendre {topic}, commence par l'idee principale puis observe le code.",
]
CLOSERS = [
    "Teste ensuite une petite modification pour verifier que tu as compris.",
    "Lis le resultat obtenu avant de passer a l'etape suivante.",
    "Garde l'exemple simple au debut, puis augmente progressivement la difficulte.",
]


def segment(text: str, bold: bool | None = None) -> dict[str, Any]:
    return {"text": text, "bold": bold, "italic": None, "underline": None, "lineThrough": None, "color": None, "link": None}


def slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-") or "lesson"


def language_for(topic_key: str) -> str:
    if topic_key in {"web.css", "web.flexbox", "web.grid", "web.responsive"}:
        return "css"
    if topic_key == "web.html":
        return "html"
    if topic_key.startswith("ux."):
        return "text"
    return "python"


def make_table(topic: str, spec: dict[str, Any]) -> dict[str, Any]:
    rows = [
        ["Definition", random.choice(spec["definition"])],
        ["Utilite", random.choice(spec["why"])],
        ["A pratiquer", f"Modifier un exemple lie a {topic}."],
    ]
    return {
        "title": "Resume rapide",
        "description": "Points essentiels a retenir.",
        "columns": 2,
        "rows": len(rows),
        "header": [
            {"children": [segment("Point", True)], "colSpan": 1, "rowSpan": 1},
            {"children": [segment("Explication", True)], "colSpan": 1, "rowSpan": 1},
        ],
        "body": [
            {"cells": [
                {"children": [segment(row[0])], "colSpan": 1, "rowSpan": 1},
                {"children": [segment(row[1])], "colSpan": 1, "rowSpan": 1},
            ]}
            for row in rows
        ],
        "footer": None,
    }


def make_output(topic: str, topic_key: str, level: str, duration: int, blocks: list[str], requirements: list[str]) -> dict[str, Any]:
    spec = TOPIC_SPECS[topic_key]
    title = topic.strip().capitalize()
    difficulty = {"beginner": 1, "intermediate": 2, "advanced": 3}[level]
    tags = list(dict.fromkeys([topic_key.replace(".", "-"), *spec["tags"], *topic.split()]))[:10]
    intro = random.choice(OPENERS).format(topic=topic)
    definition = random.choice(spec["definition"])
    why = random.choice(spec["why"])
    close = random.choice(CLOSERS)
    code = random.choice(spec["code"])
    elements: list[dict[str, Any]] = []

    if "text" in blocks:
        elements.append({"kind": "text", "text": {"children": [segment(f"{intro} {definition} {why} {close}")]}})
    if "quote" in blocks:
        elements.append({"kind": "quote", "quote": {"children": [segment(f"A retenir: {definition}")]}})
    if "codeExample" in blocks:
        elements.append({"kind": "codeExample", "codeExample": {"language": language_for(topic_key), "code": code}})
    if "list" in blocks:
        steps = ["Lire l'objectif", "Observer l'exemple", "Modifier une valeur", "Verifier le resultat"]
        random.shuffle(steps)
        elements.append({"kind": "list", "list": {"ordered": True, "elements": [segment(step) for step in steps[:3]]}})
    if "table" in blocks:
        elements.append({"kind": "table", "table": make_table(topic, spec)})
    if "mermaid" in blocks:
        elements.append({"kind": "mermaidDiagram", "mermaidDiagram": {"title": "Processus", "description": "Schema simple pour comprendre le chemin d'apprentissage.", "code": spec["mermaid"], "alt": f"Diagramme pour {topic}"}})
    if "tip" in blocks:
        tip_text = random.choice([f"Commence par un exemple court avant de complexifier {topic}.", "Relis chaque resultat avant de continuer.", "Explique la notion avec tes propres mots apres l'exemple."])
        elements.append({"kind": "tip", "tip": {"backgroundColor": "--color-blue-500", "iconLabel": "info", "title": {"text": "Astuce", "bold": True}, "description": [segment(tip_text)]}})

    quiz_templates = [
        f"Quel est le role principal de {topic} ?",
        f"Pourquoi utiliser {topic} dans un exercice ?",
        f"Quelle phrase decrit le mieux {topic} ?",
    ]
    correct = definition
    distractors = ["Pour ignorer les exemples pratiques.", "Pour memoriser sans comprendre.", "Pour supprimer toute structure du code."]
    random.shuffle(distractors)
    return {
        "metadata": {
            "title": title,
            "slug": slugify(title),
            "language": "fr",
            "difficulty": difficulty,
            "estimatedTime": duration,
            "tags": tags,
            "description": f"Lecon sur {topic} avec exemples, pratique et validation.",
        },
        "content": {"heading": title, "elements": elements},
        "quiz": [{"question": random.choice(quiz_templates), "options": [correct, *distractors[:2]], "correctIndex": 0}],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a diverse synthetic Opus Lab content-generation dataset.")
    parser.add_argument("--rows", type=int, default=15000)
    parser.add_argument("--output", default="data/generated_content_dataset_15k.jsonl")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    random.seed(args.seed)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    topic_keys = list(TOPIC_SPECS.keys())

    with output.open("w", encoding="utf-8") as handle:
        for index in range(args.rows):
            topic_key = random.choice(topic_keys)
            spec = TOPIC_SPECS[topic_key]
            topic = random.choice(spec["topics"])
            level = random.choice(LEVELS)
            duration = random.choice(DURATIONS)
            blocks = random.choice(BLOCK_SETS)
            requirements = random.sample(REQUIREMENTS, k=random.randint(2, 6))
            input_payload = {
                "topic": topic,
                "level": level,
                "language": "fr",
                "duration": duration,
                "requirements": requirements,
                "preferredBlocks": blocks,
            }
            row = {
                "id": f"synthetic-{index + 1:05d}",
                "input": input_payload,
                "output": make_output(topic, topic_key, level, duration, blocks, requirements),
                "topicLabel": topic_key,
                "blockLabels": blocks,
                "difficulty": {"beginner": 1, "intermediate": 2, "advanced": 3}[level],
                "text": " ".join([topic, topic_key, level, " ".join(requirements), " ".join(blocks)]),
            }
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(f"Generated {args.rows} diverse rows at {output}")


if __name__ == "__main__":
    main()

