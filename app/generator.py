from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:
    import joblib
except Exception:  # pragma: no cover
    joblib = None

from .analyzer import normalize_text, quiz_candidates, suggested_blocks
from .schemas import GenerateLessonRequest, GeneratedLessonResponse, QuizCandidate


TOPIC_SPECS: dict[str, dict[str, Any]] = {
    "python.indentation": {
        "titles": ["Indentation en Python", "Comprendre les blocs indentes", "Syntaxe et indentation"],
        "terms": ["indentation", "indente", "bloc", "espaces", "syntaxe", "if", "else"],
        "tags": ["python", "indentation", "syntaxe", "blocs", "conditions"],
        "language": "python",
        "definition": "En Python, l'indentation sert a definir quels blocs de code appartiennent a une condition, une boucle ou une fonction.",
        "why": "Elle remplace les accolades utilisees dans d'autres langages et permet a Python de comprendre la structure du programme.",
        "code": "age = 15\n\nif age >= 13:\n    print(\"Adolescent\")\nelse:\n    print(\"Enfant\")",
        "practice": ["Ecris une condition if.", "Ajoute 4 espaces avant les lignes du bloc.", "Teste le code puis change la valeur pour observer le chemin execute."],
        "mistake": "Ne melange pas tabulations et espaces: utilise 4 espaces par niveau d'indentation.",
        "tip": "Quand une ligne se termine par deux-points, le bloc suivant doit etre indente.",
    },
    "python.variables": {
        "titles": ["Les variables en Python", "Stocker des valeurs avec les variables", "Variables et affectation"],
        "terms": ["variable", "valeur", "affectation", "nom", "memoire"],
        "tags": ["python", "variables", "affectation", "types"],
        "language": "python",
        "definition": "Une variable sert a stocker une valeur en memoire pour pouvoir la reutiliser, la modifier ou l'afficher plus tard dans un programme.",
        "why": "Elle evite de repeter les memes valeurs partout et rend le code plus lisible.",
        "code": "nom = \"Baha\"\nage = 15\n\nprint(\"Nom:\", nom)\nprint(\"Age:\", age)",
        "practice": ["Cree une variable prenom.", "Stocke ton age dans une deuxieme variable.", "Affiche les deux valeurs avec print()."],
        "mistake": "Ne mets pas d'espace dans le nom d'une variable: utilise mon_age plutot que mon age.",
        "tip": "Choisis des noms explicites: score, prenom ou age sont plus clairs que x ou a.",
    },
    "python.input": {
        "titles": ["Demander une entree avec input", "Entrees utilisateur en Python", "Lire une valeur au clavier"],
        "terms": ["input", "entree", "utilisateur", "terminal", "chaine"],
        "tags": ["python", "input", "terminal", "interaction"],
        "language": "python",
        "definition": "La fonction input() met le programme en pause et attend que l'utilisateur saisisse une valeur dans le terminal.",
        "why": "Elle rend le script interactif, parce que le resultat depend de ce que l'utilisateur ecrit.",
        "code": "nom = input(\"Quel est ton nom ? \")\nprint(\"Bonjour\", nom)",
        "practice": ["Demande le prenom de l'utilisateur.", "Stocke la reponse dans une variable.", "Affiche un message personnalise."],
        "mistake": "input() retourne toujours du texte. Pour faire un calcul, convertis avec int() ou float().",
        "tip": "Ecris une question claire dans input() pour guider l'utilisateur.",
    },
    "python.print": {
        "titles": ["Afficher du texte avec print", "La fonction print", "Sorties simples en Python"],
        "terms": ["print", "affichage", "terminal", "sortie", "message"],
        "tags": ["python", "print", "terminal", "debug"],
        "language": "python",
        "definition": "La fonction print() affiche une valeur, un texte ou le contenu d'une variable dans le terminal.",
        "why": "Elle aide a montrer un resultat et a verifier rapidement ce que fait un programme.",
        "code": "message = \"Bonjour Python\"\nprint(message)\nprint(\"Longueur:\", len(message))",
        "practice": ["Cree une variable message.", "Affiche-la avec print().", "Ajoute une deuxieme ligne avec une autre valeur."],
        "mistake": "N'oublie pas les parentheses: print \"Bonjour\" n'est pas valide en Python 3.",
        "tip": "Pendant l'apprentissage, print() est tres utile pour comprendre l'etat de tes variables.",
    },
    "python.conditions": {
        "titles": ["Conditions if else", "Prendre une decision en Python", "Logique conditionnelle"],
        "terms": ["condition", "if", "else", "elif", "booleen"],
        "tags": ["python", "conditions", "booleens", "indentation"],
        "language": "python",
        "definition": "Une condition permet d'executer un bloc de code seulement si une expression est vraie.",
        "why": "Elle permet au programme de choisir entre plusieurs chemins selon les donnees.",
        "code": "age = 16\n\nif age >= 18:\n    print(\"Majeur\")\nelse:\n    print(\"Mineur\")",
        "practice": ["Cree une variable age.", "Teste si age est superieur ou egal a 18.", "Affiche un message different dans if et else."],
        "mistake": "Le bloc apres if ou else doit etre indente, sinon Python ne sait pas quelles lignes appartiennent a la condition.",
        "tip": "Lis la condition comme une question: est-ce que cette expression est vraie ?",
    },
    "python.loops": {
        "titles": ["Les boucles for et while", "Repeter des actions", "Iterations en Python"],
        "terms": ["boucle", "for", "while", "iteration", "repeter"],
        "tags": ["python", "boucles", "iteration", "range"],
        "language": "python",
        "definition": "Une boucle repete un bloc d'instructions plusieurs fois, soit pour parcourir une sequence, soit tant qu'une condition reste vraie.",
        "why": "Elle evite de copier-coller plusieurs fois les memes lignes de code.",
        "code": "for nombre in range(3):\n    print(\"Tour\", nombre)",
        "practice": ["Utilise range(5).", "Affiche chaque nombre dans la boucle.", "Modifie la limite pour observer le resultat."],
        "mistake": "Attention aux boucles while sans condition de sortie: elles peuvent tourner sans fin.",
        "tip": "Utilise for quand tu connais la collection ou le nombre de repetitions.",
    },
    "python.functions": {
        "titles": ["Creer une fonction", "Fonctions Python", "Organiser le code avec def"],
        "terms": ["fonction", "def", "return", "parametre", "appel"],
        "tags": ["python", "fonctions", "def", "return"],
        "language": "python",
        "definition": "Une fonction regroupe des instructions reutilisables sous un nom et peut retourner un resultat.",
        "why": "Elle organise le code, reduit la duplication et facilite les tests.",
        "code": "def saluer(nom):\n    return f\"Bonjour {nom}\"\n\nmessage = saluer(\"Baha\")\nprint(message)",
        "practice": ["Cree une fonction saluer.", "Ajoute un parametre nom.", "Retourne un message puis affiche-le."],
        "mistake": "return renvoie une valeur; print affiche seulement dans le terminal. Les deux n'ont pas le meme role.",
        "tip": "Si un bloc de code sert plusieurs fois, transforme-le en fonction.",
    },
    "web.html": {
        "titles": ["Structure HTML", "Balises HTML essentielles", "Construire une page HTML"],
        "terms": ["html", "balise", "page", "titre", "paragraphe"],
        "tags": ["html", "web", "balises", "structure"],
        "language": "html",
        "definition": "HTML structure le contenu d'une page web avec des balises comme h1, p, a ou img.",
        "why": "Une structure claire aide le navigateur, les moteurs de recherche et les lecteurs d'ecran a comprendre la page.",
        "code": "<h1>Bienvenue</h1>\n<p>Voici ma premiere page web.</p>\n<a href=\"https://example.com\">Voir plus</a>",
        "practice": ["Ajoute un titre h1.", "Ajoute un paragraphe p.", "Ajoute un lien a."],
        "mistake": "Ferme correctement les balises qui ont un contenu, comme <p>...</p>.",
        "tip": "Commence par une structure simple avant d'ajouter le style CSS.",
    },
    "web.css": {
        "titles": ["Styliser avec CSS", "Bases de CSS", "Couleurs et mise en page"],
        "terms": ["css", "style", "couleur", "classe", "layout"],
        "tags": ["css", "web", "style", "layout"],
        "language": "css",
        "definition": "CSS controle l'apparence d'une page: couleurs, espacements, tailles, alignements et responsive design.",
        "why": "Il separe le contenu HTML de la presentation visuelle.",
        "code": ".card {\n  padding: 16px;\n  border-radius: 8px;\n  background: #0f172a;\n  color: white;\n}",
        "practice": ["Cree une classe card.", "Ajoute un padding.", "Change la couleur de fond."],
        "mistake": "N'oublie pas le point devant une classe CSS: .card cible class=\"card\".",
        "tip": "Regroupe les styles repetes dans des classes reutilisables.",
    },
    "web.flexbox": {
        "titles": ["Flexbox CSS", "Aligner des elements avec Flexbox", "Layout flexible en CSS"],
        "terms": ["flexbox", "display flex", "justify-content", "align-items", "gap", "axe principal", "axe secondaire"],
        "tags": ["css", "flexbox", "layout", "alignement", "responsive"],
        "language": "css",
        "definition": "Flexbox est un module CSS qui organise les elements d'un conteneur sur un axe principal et un axe secondaire.",
        "why": "Il facilite l'alignement, l'espacement et la distribution des elements sans calculer les tailles a la main.",
        "code": ".container {\n  display: flex;\n  gap: 16px;\n  justify-content: center;\n  align-items: center;\n}\n\n.item {\n  padding: 12px;\n  background: #38bdf8;\n}",
        "practice": ["Cree un conteneur avec display: flex.", "Ajoute gap pour espacer les elements.", "Teste justify-content puis align-items pour changer l'alignement."],
        "mistake": "Ne mets pas justify-content sur l'enfant: les proprietes principales de Flexbox se placent sur le conteneur.",
        "tip": "Pense toujours au conteneur flex avant de modifier les elements enfants.",
    },
    "web.grid": {
        "titles": ["CSS Grid", "Creer une grille CSS", "Layout en colonnes avec Grid"],
        "terms": ["grid", "display grid", "grid-template-columns", "colonnes", "lignes", "gap"],
        "tags": ["css", "grid", "layout", "colonnes", "responsive"],
        "language": "css",
        "definition": "CSS Grid permet de construire une mise en page en lignes et colonnes.",
        "why": "Il est pratique pour organiser des cartes, tableaux de bord ou sections complexes en deux dimensions.",
        "code": ".gallery {\n  display: grid;\n  grid-template-columns: repeat(3, 1fr);\n  gap: 16px;\n}\n\n.card {\n  padding: 16px;\n}",
        "practice": ["Cree un conteneur avec display: grid.", "Definis les colonnes avec grid-template-columns.", "Ajoute gap pour separer les cartes."],
        "mistake": "N'utilise pas Grid pour un simple alignement horizontal: Flexbox est souvent plus simple.",
        "tip": "Utilise Grid pour structurer une zone en lignes et colonnes.",
    },
    "web.responsive": {
        "titles": ["Responsive design CSS", "Adapter une interface aux ecrans", "Media queries CSS"],
        "terms": ["responsive", "media query", "mobile", "desktop", "breakpoint", "ecran"],
        "tags": ["css", "responsive", "mobile", "media-query", "layout"],
        "language": "css",
        "definition": "Le responsive design adapte une interface a la taille de l'ecran, du mobile au desktop.",
        "why": "Il garde le contenu lisible et utilisable sur plusieurs appareils.",
        "code": ".layout {\n  display: grid;\n  grid-template-columns: 1fr 1fr;\n  gap: 20px;\n}\n\n@media (max-width: 768px) {\n  .layout {\n    grid-template-columns: 1fr;\n  }\n}",
        "practice": ["Commence par une version mobile simple.", "Ajoute un breakpoint avec @media.", "Verifie que les textes et cartes restent lisibles."],
        "mistake": "Ne fixe pas toutes les largeurs en pixels: cela casse souvent l'affichage mobile.",
        "tip": "Teste toujours le rendu avec une largeur mobile et une largeur desktop.",
    },
    "ux.ui": {
        "titles": ["Bases UX/UI", "Comprendre l'experience utilisateur", "Interface claire et parcours utilisateur"],
        "terms": ["ux", "ui", "interface", "utilisateur", "wireframe", "prototype", "parcours"],
        "tags": ["ux", "ui", "design", "wireframe", "prototype"],
        "language": "text",
        "definition": "L'UX/UI combine l'organisation du parcours utilisateur et la presentation visuelle de l'interface.",
        "why": "Une bonne interface aide l'utilisateur a comprendre quoi faire sans effort inutile.",
        "code": "Objectif utilisateur: s'inscrire a un cours\nEcran 1: choisir le cours\nEcran 2: verifier le plan\nEcran 3: payer\nEcran 4: acceder au contenu",
        "practice": ["Identifie l'objectif principal de l'utilisateur.", "Dessine un wireframe simple.", "Teste si chaque action importante est visible."],
        "mistake": "Ne commence pas par les couleurs: clarifie d'abord le parcours, les priorites et les actions.",
        "tip": "Un bon ecran rend l'action principale evidente et reduit les distractions.",
    },
    "ux.accessibility": {
        "titles": ["Accessibilite UI", "Concevoir une interface accessible", "Lisibilite et contrastes"],
        "terms": ["accessibilite", "accessibility", "contraste", "clavier", "aria", "lisibilite"],
        "tags": ["ux", "ui", "accessibilite", "contraste", "a11y"],
        "language": "text",
        "definition": "L'accessibilite rend une interface utilisable par plus de personnes, y compris avec clavier, lecteur d'ecran ou faible vision.",
        "why": "Elle ameliore la qualite du produit et evite d'exclure des utilisateurs.",
        "code": "Checklist:\n- Contraste suffisant\n- Boutons accessibles au clavier\n- Labels clairs\n- Textes lisibles\n- Etats focus visibles",
        "practice": ["Verifie le contraste texte/fond.", "Teste la navigation au clavier.", "Ajoute des labels clairs aux champs."],
        "mistake": "Ne te fie pas uniquement a la couleur pour transmettre une information importante.",
        "tip": "Si l'interface marche bien au clavier, elle est souvent plus robuste pour tout le monde.",
    },
    "data.visualization": {
        "titles": ["Visualiser des donnees", "Graphiques simples", "Comprendre un dataset"],
        "terms": ["data", "donnees", "graphique", "tableau", "visualisation"],
        "tags": ["data", "visualisation", "pandas", "analyse"],
        "language": "python",
        "definition": "La visualisation transforme des donnees brutes en tableaux ou graphiques plus faciles a interpreter.",
        "why": "Elle aide a repérer rapidement des tendances, valeurs extremes ou comparaisons.",
        "code": "import pandas as pd\n\ndata = pd.DataFrame({\"score\": [12, 15, 18]})\nprint(data.describe())",
        "practice": ["Charge quelques valeurs.", "Calcule un resume statistique.", "Repere la valeur minimale et maximale."],
        "mistake": "Un graphique peut etre trompeur si les donnees sont incompletes ou mal nettoyees.",
        "tip": "Avant de visualiser, verifie les colonnes, les types et les valeurs manquantes.",
    },
}

LEVEL_TO_DIFFICULTY = {"beginner": 1, "debutant": 1, "intermediate": 2, "intermediaire": 2, "advanced": 3, "avance": 3}
LEVEL_LABEL = {"beginner": "debutant", "debutant": "debutant", "intermediate": "intermediaire", "intermediaire": "intermediaire", "advanced": "avance", "avance": "avance"}


def segment(text: str, bold: bool | None = None) -> dict[str, Any]:
    return {"text": text, "bold": bold, "italic": None, "underline": None, "lineThrough": None, "color": None, "link": None}


def slugify(value: str) -> str:
    value = value.lower().strip()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    return value.strip("-") or "lesson"


def pretty_topic(value: str) -> str:
    cleaned = re.sub(r"\s+", " ", value.strip())
    return cleaned[:1].upper() + cleaned[1:] if cleaned else "Lecon generee"


def normalize_topic_prompt(value: str) -> str:
    normalized = normalize_text(value)
    replacements = {
        "identation": "indentation",
        "indentation en python": "indentation python",
    }
    for wrong, right in replacements.items():
        normalized = normalized.replace(wrong, right)
    return normalized


def contains_concept(text: str, alias: str) -> bool:
    alias = normalize_topic_prompt(alias)
    if len(alias) <= 4:
        return re.search(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", text) is not None
    return alias in text


def explicit_topic_key(text: str) -> str | None:
    lowered = normalize_topic_prompt(text)
    rules = [
        ("python.conditions", ["if else", "if/else", "if-else", "elif", "condition python", "conditions python", "logique conditionnelle"]),
        ("python.indentation", ["indentation", "bloc indente", "4 espaces", "quatre espaces"]),
        ("web.flexbox", ["flexbox", "display flex", "justify content", "justify-content", "align items", "align-items", "layout flex"]),
        ("web.grid", ["css grid", "display grid", "grid-template", "grille css"]),
        ("web.html", ["html", "base html", "balise", "balises html", "page html", "structure html"]),
        ("web.responsive", ["responsive", "media query", "mobile first", "breakpoint", "adapter ecran"]),
        ("ux.accessibility", ["accessibilite", "accessibility", "contraste", "aria", "lecteur d ecran", "navigation clavier"]),
        ("ux.ui", ["ux/ui", "ux ui", "ui ux", "ui", "ux", "l'ui", "l'ux", "difference entre ui et ux", "wireframe", "prototype", "parcours utilisateur", "experience utilisateur", "interface utilisateur"]),
    ]
    for key, aliases in rules:
        if any(contains_concept(lowered, alias) for alias in aliases):
            return key
    return None


def detect_topic(text: str) -> str:
    lowered = normalize_topic_prompt(text)
    explicit = explicit_topic_key(lowered)
    if explicit:
        return explicit
    best_key = "python.variables"
    best_score = -1
    for key, spec in TOPIC_SPECS.items():
        score = sum(1 for term in spec["terms"] + spec["tags"] if term in lowered)
        if score > best_score:
            best_key = key
            best_score = score
    return best_key


def mermaid_for(topic_key: str) -> str:
    if topic_key == "python.variables":
        return "flowchart TD\n  A[Choisir un nom] --> B[Affecter une valeur]\n  B --> C[Utiliser la variable]\n  C --> D{Valeur modifiee ?}\n  D -->|Oui| E[Reaffecter]\n  D -->|Non| F[Afficher ou calculer]"
    if topic_key == "python.print":
        return "flowchart TD\n  A[Preparer une valeur] --> B[Appeler print]\n  B --> C[Envoyer au terminal]\n  C --> D[Lire le resultat affiche]"
    if topic_key == "web.html":
        return "flowchart TD\n  A[Page HTML] --> B[Titre h1]\n  A --> C[Paragraphe p]\n  A --> D[Lien a]\n  A --> E[Image img]\n  B --> F[Contenu visible]\n  C --> F\n  D --> F\n  E --> F"
    if topic_key == "web.css":
        return "flowchart TD\n  A[Selecteur CSS] --> B[Proprietes]\n  B --> C[Couleurs]\n  B --> D[Espacements]\n  B --> E[Typographie]\n  C --> F[Style applique]\n  D --> F\n  E --> F"
    if topic_key == "data.visualization":
        return "flowchart TD\n  A[Donnees brutes] --> B[Nettoyage]\n  B --> C[Resume statistique]\n  C --> D[Tableau ou graphique]\n  D --> E[Interpretation]"
    if topic_key == "web.flexbox":
        return "flowchart LR\n  A[Conteneur flex] --> B[display flex]\n  B --> C[Definir l axe principal]\n  C --> D[justify-content]\n  C --> E[align-items]\n  B --> F[gap pour espacer]"
    if topic_key == "web.grid":
        return "flowchart TD\n  A[Conteneur grid] --> B[display grid]\n  B --> C[Definir les colonnes]\n  C --> D[grid-template-columns]\n  B --> E[gap entre les cellules]"
    if topic_key == "web.responsive":
        return "flowchart TD\n  A[Design mobile] --> B[Largeur disponible]\n  B --> C{Breakpoint atteint ?}\n  C -->|Oui| D[Changer layout avec media query]\n  C -->|Non| E[Garder layout simple]"
    if topic_key == "ux.ui":
        return "flowchart TD\n  A[Besoin utilisateur] --> B[Parcours]\n  B --> C[Wireframe]\n  C --> D[Interface visuelle]\n  D --> E[Test utilisateur]"
    if topic_key == "ux.accessibility":
        return "flowchart TD\n  A[Interface] --> B[Contraste]\n  A --> C[Clavier]\n  A --> D[Labels]\n  B --> E[Experience plus inclusive]\n  C --> E\n  D --> E"
    if topic_key == "python.indentation":
        return "flowchart TD\n  A[Lire une ligne avec deux-points] --> B[Indentation du bloc]\n  B --> C{Condition vraie ?}\n  C -->|Oui| D[Executer le bloc indente]\n  C -->|Non| E[Passer au bloc else ou continuer]\n  D --> F[Retour au niveau precedent]\n  E --> F"
    if topic_key == "python.conditions":
        return "flowchart TD\n  A[Lire la valeur] --> B{Condition vraie ?}\n  B -->|Oui| C[Executer le bloc if]\n  B -->|Non| D[Executer le bloc else]\n  C --> E[Continuer le programme]\n  D --> E"
    if topic_key == "python.input":
        return "flowchart TD\n  A[Afficher une question] --> B[L utilisateur saisit une valeur]\n  B --> C[Stocker dans une variable]\n  C --> D[Utiliser la valeur]\n  D --> E[Afficher le resultat]"
    if topic_key == "python.loops":
        return "flowchart TD\n  A[Debut de la boucle] --> B{Encore un element ?}\n  B -->|Oui| C[Executer le bloc]\n  C --> D[Passer a l element suivant]\n  D --> B\n  B -->|Non| E[Fin]"
    if topic_key == "python.functions":
        return "flowchart TD\n  A[Definir la fonction] --> B[Recevoir les parametres]\n  B --> C[Executer les instructions]\n  C --> D[Retourner un resultat]\n  D --> E[Appeler la fonction]"
    return "flowchart TD\n  A[Comprendre la notion] --> B[Observer un exemple]\n  B --> C[Modifier le code]\n  C --> D[Executer]\n  D --> E[Verifier le resultat]"


def base_element(kind: str) -> dict[str, Any]:
    return {"kind": kind, "text": None, "image": None, "video": None, "codeExample": None, "quote": None, "table": None, "list": None, "tip": None, "mermaidDiagram": None}


def make_table(topic_key: str) -> dict[str, Any]:
    spec = TOPIC_SPECS[topic_key]
    rows = [
        [spec["terms"][0], spec["definition"]],
        ["Pourquoi", spec["why"]],
        ["Erreur frequente", spec["mistake"]],
    ]
    return {
        "title": "Resume de la notion",
        "description": "Tableau genere par le modele ML pour structurer les points importants.",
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


def concept_instruction(topic_key: str) -> str:
    if topic_key.startswith("ux."):
        return "Commence par lire l'exemple, puis adapte le parcours ou l'ecran a un autre cas utilisateur."
    if topic_key.startswith("web."):
        return "Commence par lire l'exemple, puis modifie une propriete pour observer l'effet dans la page."
    if topic_key.startswith("data."):
        return "Commence par lire l'exemple, puis change quelques valeurs pour observer l'effet sur le resultat."
    return "Commence par lire l'exemple, puis modifie une valeur pour observer l'effet dans le terminal ou le navigateur."


def example_element_for(topic_key: str, spec: dict[str, Any]) -> dict[str, Any]:
    if topic_key.startswith("ux."):
        item = base_element("quote")
        item["quote"] = {"children": [segment(f"Exemple pratique: {spec['code']}")]}
        return item
    item = base_element("codeExample")
    item["codeExample"] = {"language": spec["language"], "code": spec["code"]}
    return item


def make_quiz(topic_title: str, topic_key: str) -> list[QuizCandidate]:
    spec = TOPIC_SPECS[topic_key]
    return [
        QuizCandidate(
            question=f"Quel est le role principal de {topic_title.lower()} ?",
            options=[spec["definition"], "Memoriser la syntaxe sans pratiquer.", "Eviter d'utiliser des exemples."],
            correctIndex=0,
            score=1,
            explanation="La bonne reponse reprend l'objectif central de la notion.",
        ),
        QuizCandidate(
            question="Quelle est une bonne pratique liee a cette notion ?",
            options=[spec["tip"], spec["mistake"], "Supprimer les noms explicites du code."],
            correctIndex=0,
            score=1,
            explanation="La bonne pratique aide a ecrire un code plus clair et plus fiable.",
        ),
    ]


def build_lesson(topic: str, topic_key: str, level: str, duration: int, language: str, preferred_blocks: list[str]) -> dict[str, Any]:
    spec = TOPIC_SPECS[topic_key]
    title = pretty_topic(topic) if topic.strip() else spec["titles"][0]
    difficulty = LEVEL_TO_DIFFICULTY.get(level, 1)
    level_label = LEVEL_LABEL.get(level, "debutant")
    blocks = preferred_blocks or ["text", "codeExample", "list", "tip"]
    elements: list[dict[str, Any]] = []

    if "text" in blocks:
        intro = base_element("text")
        intro["text"] = {"children": [
            segment(f"Objectif: ", True),
            segment(f"comprendre {title.lower()} et savoir l'appliquer dans un petit exercice. "),
            segment(f"{spec['definition']} {spec['why']} Cette version est adaptee a un niveau {level_label}.")
        ]}
        elements.append(intro)

        concept = base_element("text")
        concept["text"] = {"children": [
            segment("A retenir: ", True),
            segment(f"la notion repose sur {', '.join(spec['terms'][:3])}. {concept_instruction(topic_key)}")
        ]}
        elements.append(concept)

    if "codeExample" in blocks or "code" in blocks:
        elements.append(example_element_for(topic_key, spec))

    if "list" in blocks:
        item = base_element("list")
        item["list"] = {"ordered": True, "elements": [segment(step) for step in spec["practice"]]}
        elements.append(item)

    if "table" in blocks:
        item = base_element("table")
        item["table"] = make_table(topic_key)
        elements.append(item)

    if "mermaid" in blocks or "mermaidDiagram" in blocks:
        item = base_element("mermaidDiagram")
        item["mermaidDiagram"] = {"title": "Processus d'apprentissage", "description": "Vue simple des etapes pour passer de la notion a la pratique.", "code": mermaid_for(topic_key), "alt": f"Diagramme Mermaid pour {title}"}
        elements.append(item)

    if "tip" in blocks:
        tip = base_element("tip")
        tip["tip"] = {"backgroundColor": "--color-blue-500", "iconLabel": "info", "title": {"text": "Astuce", "bold": True}, "description": [segment(spec["tip"])]}
        elements.append(tip)

        warning = base_element("quote")
        warning["quote"] = {"children": [segment(f"Erreur frequente: {spec['mistake']}")]}
        elements.append(warning)

    return {
        "metadata": {
            "title": title,
            "slug": slugify(title),
            "language": language,
            "difficulty": difficulty,
            "estimatedTime": duration,
            "tags": list(dict.fromkeys([*spec["tags"], *spec["terms"][:3]]))[:10],
            "description": f"Lecon generee pour apprendre {title.lower()} avec explication, exemple, pratique et verification.",
        },
        "content": {"heading": title, "elements": elements},
    }


@dataclass
class GenerativeModelBundle:
    topic_model: object | None = None
    block_model: object | None = None
    retrieval_model: object | None = None
    examples: list[dict[str, Any]] | None = None


class LessonGenerator:
    def __init__(self, model_dir: str | Path = "models") -> None:
        self.model_dir = Path(model_dir)
        self.bundle = self._load_models()

    def _load_models(self) -> GenerativeModelBundle:
        if joblib is None:
            return GenerativeModelBundle()
        topic_path = self.model_dir / "topic_classifier.joblib"
        block_path = self.model_dir / "block_multilabel.joblib"
        retrieval_path = self.model_dir / "retrieval_vectorizer.joblib"
        examples_path = self.model_dir / "retrieval_examples.joblib"
        return GenerativeModelBundle(
            topic_model=joblib.load(topic_path) if topic_path.exists() else None,
            block_model=joblib.load(block_path) if block_path.exists() else None,
            retrieval_model=joblib.load(retrieval_path) if retrieval_path.exists() else None,
            examples=joblib.load(examples_path) if examples_path.exists() else None,
        )

    def generate(self, request: GenerateLessonRequest) -> GeneratedLessonResponse:
        prompt = " ".join([request.topic, request.courseTitle or "", request.lessonTitle or "", " ".join(request.requirements)])
        normalized_prompt = normalize_topic_prompt(prompt)
        locked_topic_key = explicit_topic_key(normalized_prompt)
        topic_key = locked_topic_key or detect_topic(prompt)
        source = "rich-template-fallback"
        confidence = 0.68

        if self.bundle.topic_model is not None and locked_topic_key is None:
            try:
                predicted = str(self.bundle.topic_model.predict([prompt])[0])
                if predicted in TOPIC_SPECS:
                    topic_key = predicted
                    source = "trained-hybrid-generator-v2"
                    confidence = 0.86
            except Exception:
                pass

        blocks = request.preferredBlocks or suggested_blocks(prompt)
        if not request.preferredBlocks and self.bundle.block_model is not None:
            try:
                block_bundle = self.bundle.block_model
                if isinstance(block_bundle, tuple):
                    block_model, mlb = block_bundle
                    predicted_matrix = block_model.predict([prompt])
                    predicted_blocks = list(mlb.inverse_transform(predicted_matrix)[0])
                else:
                    predicted_blocks = list(block_bundle.predict([prompt])[0])
                if predicted_blocks:
                    blocks = [str(block) for block in predicted_blocks]
                    source = "trained-hybrid-generator-v2"
            except Exception:
                pass

        if "text" not in blocks:
            blocks.insert(0, "text")
        if "codeExample" not in blocks and topic_key.startswith(("python", "web", "data")):
            blocks.append("codeExample")
        if "tip" not in blocks:
            blocks.append("tip")

        lesson_topic = TOPIC_SPECS[topic_key]["titles"][0].lower() if locked_topic_key else request.topic
        lesson = build_lesson(lesson_topic, topic_key, request.level, request.duration, request.language, blocks)
        quiz = make_quiz(lesson["metadata"]["title"], topic_key)
        if not quiz:
            quiz = quiz_candidates(TOPIC_SPECS[topic_key]["definition"] + " " + TOPIC_SPECS[topic_key]["code"], lesson["metadata"]["tags"], lesson["metadata"]["title"])

        return GeneratedLessonResponse(
            lessonContent=lesson,
            quizCandidates=quiz,
            modelInfo={"topic": topic_key, "blocks": blocks, "confidence": confidence, "modelDir": str(self.model_dir), "version": "v2-rich-hybrid"},
            qualityWarnings=["Contenu genere en brouillon: relis, ajuste et publie seulement apres validation humaine."],
            source=source,
        )












